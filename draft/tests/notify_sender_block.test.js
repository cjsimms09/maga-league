// TERRITORY: A
// KNOWN-POSITIVE / KNOWN-NEGATIVE for the Resend 403 classifier (rule 3e).
//
// ⚠️ THE FIRST VERSION OF THIS PROBE WAS VACUOUS. Every case was blocked by the
// recipient-policy gate before it ever reached the fetch, so FOUR "known
// negatives" passed without exercising one line of the code under test. Rule
// 3f: the control needed controlling. This one seeds a real owners doc on a
// temp store so the gate opens and the fetch is actually reached, and it
// asserts the positive FIRST — if that fails, the negatives mean nothing.
const fs = require('fs'), os = require('os'), path = require('path');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'notify-probe-'));
process.env.DATA_DIR = dir;
process.env.RESEND_API_KEY = 'test-key-not-real';
const ROOT = path.resolve(__dirname, '..', '..');

const REAL_403 = '{"message":"You can only send testing emails to your own email '
  + 'address (coryjsimms@gmail.com). To send emails to other recipients, please '
  + 'verify a domain at resend.com/domains, and change the `from` address."}';

const cases = [
  { name: 'KNOWN POSITIVE — the real 403 the recap got, 12 runs running',
    status: 403, body: REAL_403, want: 'sender-domain-unverified' },
  { name: 'KNOWN NEGATIVE — a revoked API key must NOT read as a domain block',
    status: 401, body: '{"message":"API key is invalid"}', want: null },
  { name: 'KNOWN NEGATIVE — a rate limit must NOT read as a domain block',
    status: 429, body: '{"message":"Too many requests"}', want: null },
  { name: 'KNOWN NEGATIVE — Resend down must NOT read as a domain block',
    status: 503, body: 'upstream unavailable', want: null },
  { name: 'KNOWN NEGATIVE — a 403 for some OTHER reason stays a hard error',
    status: 403, body: '{"message":"This account is suspended"}', want: null },
];

(async () => {
  // seed an owners doc so the recipient gate opens
  const { setDoc } = require(path.join(ROOT, 'src/data.js'));
  await setDoc('owners', [
    { name: 'Cory', email: 'cory@example.test', active: true, is_commissioner: true },
  ]);

  let failed = 0, reached = 0;
  for (const c of cases) {
    global.fetch = async () => ({ ok: false, status: c.status, text: async () => c.body });
    delete require.cache[require.resolve(path.join(ROOT, 'src/notify.js'))];
    const { sendMail } = require(path.join(ROOT, 'src/notify.js'));
    let out;
    try {
      out = await sendMail({ to: ['cory@example.test'], subject: 's', html: 'h',
                             kind: 'commissioner-probe' });
    } catch (e) { out = { threw: e.message }; }

    // did we actually reach the code under test?
    const hitFetch = !(out && out.reason === 'recipient-not-permitted') && !(out && out.skipped);
    if (hitFetch) reached++;
    const got = out && out.reason === 'sender-domain-unverified'
      ? 'sender-domain-unverified' : null;
    const pass = got === c.want && hitFetch;
    if (!pass) failed++;
    console.log(`  ${pass ? '✅' : '❌'} ${c.name}`);
    if (!pass) console.log(`       want=${c.want} got=${got} reachedFetch=${hitFetch} `
                         + `out=${JSON.stringify(out).slice(0, 160)}`);
  }
  console.log(`\n  reached the code under test in ${reached}/${cases.length} cases`);
  if (reached !== cases.length) {
    console.log('  ⛔ A CASE THAT NEVER REACHED THE FETCH PROVES NOTHING.');
    failed++;
  }
  fs.rmSync(dir, { recursive: true, force: true });
  process.exit(failed ? 1 : 0);
})();
