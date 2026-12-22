const path = require('path');
const fs = require('fs');
const express = require('express');
const cookieSession = require('cookie-session');

const { getDoc, ensureSeeded } = require('./src/data');
const { requireLogin } = require('./src/auth');
const helpers = require('./src/helpers');

// The EJS templates live outside the esbuild bundle; find them wherever the
// runtime put them (repo root locally, /var/task in a deployed function).
function findViews() {
  const candidates = [
    path.join(__dirname, 'views'),
    path.join(process.cwd(), 'views'),
    '/var/task/views',
    path.join(__dirname, '..', '..', 'views'),
  ];
  for (const c of candidates) { try { if (fs.existsSync(c)) return c; } catch (e) {} }
  return candidates[0];
}

function createApp() {
  const app = express();
  // Static require so the function bundler always packages ejs (express's own
  // view-engine loading uses a dynamic require that bundlers can miss).
  app.engine('ejs', require('ejs').__express);
  app.set('view engine', 'ejs');
  app.set('views', findViews());

  /* THE ICON SET, ON THE APP AND NOT ON ONE ROUTER (src/icons.js, 2026-12-22).
   *
   * It was wired into the member router's locals first, and /lineup and
   * /waivers have routers of their own — so the moment the views started
   * calling `ic()`, those two pages threw `ic is not defined` and served a
   * 500. A view helper belongs to the APP, because a view does not know which
   * router rendered it; a router-scoped helper is a page that breaks the day
   * somebody moves a route. Set here, so every view on every router has it,
   * including partials shared with /login where there is no owner at all. */
  app.locals.ic = require('./src/icons').icon;
  app.use(express.urlencoded({ extended: true }));
  // JSON bodies: the prediction ledger (Phase L1) and other fetch() callers post
  // application/json. Capped small — these are single records, not uploads.
  app.use(express.json({ limit: '256kb' }));
  app.use(express.static(path.join(__dirname, 'public'))); // no-op on Netlify (CDN serves these), used by dev server
  app.set('trust proxy', 1);

  // Session middleware is created lazily: the signing secret lives in the data
  // store (generated on first boot), so there is zero env-var setup.
  let sessionMw = null;
  app.use((req, res, next) => {
    if (sessionMw) return sessionMw(req, res, next);
    ensureSeeded()
      .then(() => getDoc('config', {}))
      .then(cfg => {
        sessionMw = cookieSession({
          name: 'maga_league',
          keys: [cfg.secret || 'dev-secret'],
          maxAge: 30 * 24 * 60 * 60 * 1000,
          httpOnly: true,
          sameSite: 'lax',
          // Hardening (B parked this for A's lane): only send the session cookie
          // over HTTPS. Gated on the Netlify runtime — prod is always HTTPS, while
          // local dev and the CI server tests run over plain HTTP and must still
          // set the cookie, so `secure:true` there would silently break login.
          secure: !!process.env.NETLIFY,
        });
        sessionMw(req, res, next);
      })
      .catch(next);
  });

  // Attach the logged-in owner and template globals to every request.
  app.use((req, res, next) => {
    helpers.loadWorld()
      .then(async world => {
        req.world = world;
        req.owner = req.session.ownerId
          ? world.owners.find(o => o.id === req.session.ownerId && o.active) || null
          : null;
        res.locals.owner = req.owner;
        res.locals.money = helpers.money;
        // venmo.js's one link builder, exposed to templates so every pay
        // button can prefill amount+note (redesign catalog item 8) instead of
        // each view hand-building a bare profile URL — the exact drift
        // venmo.js's header says it exists to prevent.
        res.locals.venmoLink = (owner, opts) => require('./src/venmo').link(owner, opts);
        // matchup.js's ONE injury ladder, exposed sitewide (catalog 16) so
        // team/waivers chips can never disagree with the matchup card about
        // the same player. cell: { inj, onBye, empty }.
        res.locals.injuryFlag = require('./src/matchup').injuryFlag;
        // one timestamp voice sitewide (catalog 18) — see helpers.timeago.
        // (main's own version landed first, already deployed and wired
        // sitewide; my own src/human_time.js was a redundant parallel build
        // of the same catalog item — dropped in favor of this one, same
        // resolution as register 294's capPerPosition earlier this session.)
        res.locals.timeago = helpers.timeago;
        // Catalog item 14 ("open in Sleeper everywhere an action lives there
        // — our site is the brain, Sleeper is the hands"): the ONE verified
        // URL construction (already live on the lineup-problem NEEDS YOU row,
        // member.js) exposed site-wide so the next surface reuses it instead
        // of guessing a path. Returns null when unconfigured, so a template
        // can hide the button rather than link to a broken league.
        res.locals.sleeperLink = suffix => world.config.sleeper_league_id
          ? 'https://sleeper.com/leagues/' + world.config.sleeper_league_id + (suffix ? '/' + suffix : '')
          : null;
        res.locals.alerts = req.owner ? helpers.activeAlerts(world.alerts) : [];
        res.locals.currentPath = req.path;
        res.locals.quip = helpers.pickRandom(helpers.QUIPS);
        res.locals.chatUnread = 0;
        if (req.owner && req.path !== '/chat') {
          try { res.locals.chatUnread = await helpers.chatUnread(req.owner.id); } catch (e) { /* badge is cosmetic */ }
        }
        // Side bets waiting on you to say yes. A proposal nobody is told about
        // just sits there, so it gets a badge on the nav and a line up top —
        // the same treatment the draft clock gets, because it is the same
        // problem: somebody is waiting on you and you do not know it.
        res.locals.betsWaiting = 0;
        if (req.owner) {
          try {
            const sidebets = require('./src/sidebets');
            res.locals.betsWaiting = sidebets.awaiting(await sidebets.all(), req.owner.id).length;
          } catch (e) { /* badge is cosmetic */ }
        }
        if (res.locals.betsWaiting && req.path !== '/bank') {
          res.locals.alerts = [{
            level: 'info',
            // awaiting() now also counts a pool draft blocked on your pick, so
            // the copy names the set honestly rather than just accept/decline.
            message: `${res.locals.betsWaiting} side bet${res.locals.betsWaiting === 1 ? '' : 's'} waiting on you — answer, confirm, or make your pick.`,
            href: '/bank?section=sidebets', linkText: 'Take a look →',
          }, ...res.locals.alerts];
        }
        // Cory, 2026-08-22: "not very convenient to get to votes tab... needs
        // to be more clear." Same problem as the side-bet badge just above,
        // and the same fix: an open ballot you haven't cast is exactly the
        // "somebody is waiting on you and you do not know it" case, so it
        // gets the identical badge + top-of-page treatment, not a new
        // mechanism.
        // IN-SEASON FLAG for the nav (site review 2026-09-02, item 8): the
        // offseason "Draft Spot" page stays in the menu until the season
        // opens and comes back ~150 days later, derived from config.season_start
        // rather than edited by hand — the same shape as every other date here.
        // Verified 09-02 (Rule 3f): NOTHING writes config.season_start — no
        // form, no route, no seed — so the betting calendar already runs on
        // betlogic.defaultSeasonStart() (this year's 09-10). Same fallback
        // here, or the flag would be false forever and the parking a no-op.
        res.locals.inSeason = false;
        try {
          const cfgStart = world.config && world.config.season_start;
          const ss = Date.parse(cfgStart || require('./src/betlogic').defaultSeasonStart());
          if (!isNaN(ss)) { const now = Date.now(); res.locals.inSeason = now >= ss && now < ss + 150 * 86400000; }
        } catch (e) { /* nav cosmetic */ }
        res.locals.votesWaiting = 0;
        if (req.owner) {
          try {
            res.locals.votesWaiting = await helpers.votesAwaiting(
              helpers.activeOwners(world.owners), world.config, req.owner.id);
          } catch (e) { /* badge is cosmetic */ }
        }
        // Money you owe (redesign rule 5: "a badge means you must act" names
        // this explicitly, alongside bets waiting and open ballots — and
        // catalog item 19 folds it into the same running total). The
        // dashboard's NEEDS YOU card already surfaces this per-page (member.js);
        // this is the SAME ledger.balances() read, exposed sitewide so the
        // Finances tab carries the cue on every page, not just home.
        res.locals.duesOwed = 0;
        if (req.owner) {
          try {
            const L = require('./src/ledger');
            const bal = L.balances(world.ledger, world.owners);
            const my = bal[req.owner.id] ? bal[req.owner.id].balance : 0;
            if (Number(my) < 0) res.locals.duesOwed = Math.abs(Math.round(my));
          } catch (e) { /* badge is cosmetic */ }
        }
        if (res.locals.votesWaiting && req.path !== '/votes') {
          res.locals.alerts = [{
            level: 'info',
            message: `${res.locals.votesWaiting} vote${res.locals.votesWaiting === 1 ? '' : 's'} open and waiting on your ballot.`,
            href: '/votes', linkText: 'Cast your vote →',
          }, ...res.locals.alerts];
        }
        // Live draft-order alert: whoever is on the clock gets told, loudly.
        const season = helpers.currentSeason(world.seasons);
        if (!req.owner || !season || !season.draft_open) return next();
        helpers.draftState(season.year, helpers.activeOwners(world.owners))
          .then(draft => {
            if (draft.current) {
              const mine = draft.current.owner_id === req.owner.id;
              res.locals.alerts = [{
                level: mine ? 'urgent' : 'info',
                message: mine
                  ? `It's your turn to choose your ${season.year} draft spot. No timer — but everyone picks after you.`
                  : `Draft spots are being chosen: waiting on ${draft.current.name} (turn ${draft.current.pos} of ${draft.picks.length}).`,
                href: '/draft', linkText: mine ? 'Choose your spot →' : 'See the board →',
              }, ...res.locals.alerts];
            }
            next();
          })
          .catch(next);
      })
      .catch(next);
  });

  app.use('/', require('./src/routes/member'));
  app.use('/admin', requireLogin, require('./src/routes/admin'));

  app.use((req, res) => res.status(404).render('error', { title: 'Not Found', message: 'That page has gone missing. Sad!' }));
  app.use((err, req, res, next) => {
    console.error(err);
    // Show the underlying reason — it's a private league site and a readable
    // error beats a blind "something broke" when the commissioner reports it.
    res.status(500).render('error', {
      title: 'Error',
      message: `Something went wrong: ${err && err.message ? err.message : 'unknown error'}`,
    });
  });

  return app;
}

module.exports = { createApp };
