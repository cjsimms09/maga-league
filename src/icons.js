'use strict';
/* THE ICON SET — one answer to "what does a heading icon look like here".
 *
 * ── WHY THIS EXISTS (Cory, 2026-12-22) ──────────────────────────────────────
 * "make whole design of website look more professional and clean like an
 * actual professional site."
 *
 * Measured first: 840 emoji across 88 files, 153 distinct. On the member-site
 * views alone, 286 of them sit in CHROME position — the first thing inside a
 * heading, button, chip or nav item — and 221 sit inside prose. The chrome
 * ones are an icon system, and emoji are a bad one for three reasons that have
 * nothing to do with taste:
 *
 *   1. THEY ARE A DIFFERENT PICTURE ON EVERY DEVICE. 🏈 on an iPhone is not
 *      🏈 on a Pixel is not 🏈 on Windows. A brand that renders four ways is
 *      not a brand.
 *   2. THEY DO NOT TAKE THE INK. An emoji is full-colour and ignores
 *      `color`, so a gold heading gets a heading in gold and an icon in
 *      somebody else's palette, every time.
 *   3. THEIR METRICS ARE NOT THE TEXT'S. Emoji sit on a different baseline at
 *      a different optical size, which is why headings across this site are a
 *      pixel or two out from each other for no visible reason.
 *
 * ── THE RULES THE SET FOLLOWS ───────────────────────────────────────────────
 * One geometry: 24x24 box, 1.75 stroke, round caps and joins, no fills. One
 * colour: `currentColor`, so an icon is whatever ink its heading is — gold in
 * a money heading, red in an alarm, muted in a caption, with no extra class.
 * One size rule: `1em` square, vertically centred on the text's own baseline.
 *
 * ── WHAT IS DELIBERATELY NOT HERE ───────────────────────────────────────────
 * Emoji inside SENTENCES are prose and stay. Replacing those would be a
 * find-and-replace on the league's voice, which is not what was asked for.
 * The war room (`views/admin/warroom.ejs`) and the admin console are NOT
 * touched: they are commissioner-only tools tuned for desktop at 8 seconds a
 * pick, B's territory, and CLAUDE.md is explicit that cosmetic passes stay out
 * of them.
 *
 * ── THE FALLBACK IS LOUD, NOT SILENT ────────────────────────────────────────
 * `icon()` on an unknown name returns EMPTY STRING and records the miss on
 * `icon.missing`, and `forEmoji()` on an unmapped emoji returns null so the
 * caller can leave the original character alone. Nothing vanishes because a
 * name was typed wrong: draft/tests/icon_set.test.js reads `icon.missing` and
 * the unmapped list, so an uncovered emoji is a reported number rather than a
 * blank space somebody notices in a screenshot six weeks later.
 */

/* Path data only — the wrapper is shared, so no icon can drift on stroke
 * width, cap style or box size. Each entry is one or more <path>/<circle>
 * elements as a plain string. */
const D = {
  // ── money ────────────────────────────────────────────────────────────────
  /* A $ inside a circle is the obvious drawing and it is unreadable at 14px —
     the glyph collapses to a dot, which is what the live MONEY headings showed
     on 2026-12-22. A banknote survives the size, which is the only test that
     matters for an icon that spends its life inside a heading. */
  money: '<rect x="2.5" y="5.5" width="19" height="13" rx="2.5"/><circle cx="12" cy="12" r="2.7"/><path d="M6 9.2h.01M18 14.8h.01"/>',
  bank: '<path d="M3 10.5 12 5l9 5.5M5 10.5V19M9.5 10.5V19M14.5 10.5V19M19 10.5V19M3.5 19h17"/>',
  ledger: '<path d="M5 4h11l3 3v13H5z"/><path d="M8.5 10h7M8.5 13.5h7M8.5 17h4"/>',
  receipt: '<path d="M6 3h12v18l-2-1.4-2 1.4-2-1.4-2 1.4-2-1.4L6 21z"/><path d="M9 8h6M9 12h6"/>',
  calculator: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8.5 7.5h7M8.5 12h.01M12 12h.01M15.5 12h.01M8.5 16h.01M12 16h.01M15.5 16h.01"/>',

  // ── the game ─────────────────────────────────────────────────────────────
  football: '<path d="M20.5 3.5c-6 0-17 4-17 17 6 0 17-4 17-17Z"/><path d="M9 15l6-6M11 12.5l1.5 1.5M12.5 11l1.5 1.5"/>',
  versus: '<path d="M4 4l10 10M7.5 17.5 4 21M14 14l2.5-2.5M20 4 10 14M16.5 17.5 20 21M10 14l2.5 2.5"/>',
  trophy: '<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 5.5H4.5v1A3.5 3.5 0 0 0 8 10M17 5.5h2.5v1A3.5 3.5 0 0 1 16 10M10 14h4M9 20h6M12 14v6"/>',
  crown: '<path d="M4 17 3 7l5 4 4-6 4 6 5-4-1 10z"/><path d="M4.5 20h15"/>',
  medal: '<circle cx="12" cy="15" r="5"/><path d="M8.5 10.5 6 3h5l2 4M15.5 10.5 18 3h-5"/>',
  flagRace: '<path d="M5 21V3.5"/><path d="M5 4.5h14.5v10H5z"/><path d="M5 4.5h4.8v3.3H5zM14.7 4.5h4.8v3.3h-4.8zM9.8 7.8h4.9v3.4H9.8zM5 11.2h4.8v3.3H5zM14.7 11.2h4.8v3.3h-4.8z" fill="currentColor" stroke="none"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
  flame: '<path d="M12 21c3.3 0 6-2.4 6-5.6 0-3.9-3.3-5.6-4.3-9.4-2 1.5-2.6 3.4-2.3 5.2-1-.4-1.7-1.3-2-2.3C8 10.3 6 12.2 6 15.4 6 18.6 8.7 21 12 21Z"/>',
  dice: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M9 9h.01M15 9h.01M9 15h.01M15 15h.01M12 12h.01"/>',

  // ── people and the league ────────────────────────────────────────────────
  users: '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c0-3 2.5-5 5.5-5s5.5 2 5.5 5"/><path d="M16 5.6A3.2 3.2 0 0 1 16 14M17 14.6c2 .7 3.5 2.4 3.5 4.4"/>',
  handshake: '<path d="M4 9.5h13.5l-3.5-3.5"/><path d="M20 14.5H6.5L10 18"/>',
  vote: '<path d="M4 14.5 12 11l8 3.5-8 3.5z"/><path d="M8 12.2V5h8v7.2"/><path d="M10 8h4"/>',
  shield: '<path d="M12 3 5 6v6c0 4 3 7.3 7 9 4-1.7 7-5 7-9V6z"/>',

  // ── signals ──────────────────────────────────────────────────────────────
  check: '<path d="M4.5 12.5 9.5 17.5 19.5 6.5"/>',
  checkCircle: '<circle cx="12" cy="12" r="8.5"/><path d="M8 12.2l2.8 2.8L16 9.5"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  alert: '<path d="M12 3.5 21.5 20h-19z"/><path d="M12 9.5v4.5M12 17h.01"/>',
  noEntry: '<circle cx="12" cy="12" r="8.5"/><path d="M7.5 12h9"/>',
  bell: '<path d="M6.5 10a5.5 5.5 0 0 1 11 0c0 4 1.5 5.5 1.5 5.5H5S6.5 14 6.5 10Z"/><path d="M10 18.5a2 2 0 0 0 4 0"/>',
  lock: '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8.5 10.5V7.5a3.5 3.5 0 0 1 7 0v3"/>',
  unlock: '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8.5 10.5V7.5a3.5 3.5 0 0 1 6.8-1.2"/>',
  key: '<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v3.5M15.5 12v2.5"/>',
  hand: '<path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V11m0-1V4.5a1.5 1.5 0 0 1 3 0V11m0-.5V7a1.5 1.5 0 0 1 3 0v7a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6v-2.5a1.5 1.5 0 0 1 3 0V13"/>',
  eye: '<path d="M2.5 12S6 6.5 12 6.5 21.5 12 21.5 12 18 17.5 12 17.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>',

  // ── data ─────────────────────────────────────────────────────────────────
  chart: '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M8 17v-5M12.5 17V7.5M17 17v-8"/>',
  trendUp: '<path d="M3.5 17 10 10.5l3.5 3.5L20.5 7"/><path d="M15.5 7h5v5"/>',
  trendDown: '<path d="M3.5 7 10 13.5l3.5-3.5L20.5 17"/><path d="M15.5 17h5v-5"/>',
  scales: '<path d="M12 4.5v16M8.5 20.5h7M12 4.5a1 1 0 1 0 0-.1"/><path d="M4 8h16"/><path d="M1.5 14 4 8l2.5 6a2.5 2.5 0 0 1-5 0Z"/><path d="M17.5 14 20 8l2.5 6a2.5 2.5 0 0 1-5 0Z"/>',
  list: '<path d="M4.5 7h.01M4.5 12h.01M4.5 17h.01M9 7h10.5M9 12h10.5M9 17h10.5"/>',
  clipboard: '<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M9 5V3.5h6V5"/><path d="M9 11h6M9 15h4"/>',
  scroll: '<path d="M6 4h11v14a3 3 0 0 0 3 3H8a3 3 0 0 1-3-3V6"/><path d="M6 4a2 2 0 0 0-2 2v2h2M9 9h5M9 13h5"/>',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H19v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 18.5A2.5 2.5 0 0 1 6.5 16H19v5H6.5A2.5 2.5 0 0 1 4 18.5Z"/>',
  compass: '<circle cx="12" cy="12" r="8.5"/><path d="M15.5 8.5 13.6 13.6 8.5 15.5l1.9-5.1z"/>',
  brain: '<path d="M12 5.5a3 3 0 0 0-5.6 1.3A2.8 2.8 0 0 0 4.5 12a2.8 2.8 0 0 0 1.4 4.8A3 3 0 0 0 12 18.5zM12 5.5a3 3 0 0 1 5.6 1.3A2.8 2.8 0 0 1 19.5 12a2.8 2.8 0 0 1-1.4 4.8A3 3 0 0 1 12 18.5z"/>',
  cpu: '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/><path d="M10 3v3.5M14 3v3.5M10 17.5V21M14 17.5V21M3 10h3.5M3 14h3.5M17.5 10H21M17.5 14H21"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M15.8 15.8 20.5 20.5"/>',
  ruler: '<rect x="2.5" y="8" width="19" height="8" rx="1.5" transform="rotate(-45 12 12)"/><path d="M9 7.5l1.5 1.5M11.5 10l1.5 1.5M14 12.5l1.5 1.5"/>',

  // ── time ─────────────────────────────────────────────────────────────────
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5.2l3.2 2"/>',
  hourglass: '<path d="M7 3h10M7 21h10"/><path d="M7 3v3.5L12 12l-5 5.5V21M17 3v3.5L12 12l5 5.5V21"/>',
  calendar: '<rect x="3.5" y="5.5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3.5v4M16 3.5v4"/>',
  repeat: '<path d="M4 10V8.5a3 3 0 0 1 3-3h10l-2.5-2.5M20 14v1.5a3 3 0 0 1-3 3H7l2.5 2.5"/>',
  undo: '<path d="M4 9h10a5 5 0 0 1 0 10h-4"/><path d="M4 9l4-4M4 9l4 4"/>',
  shuffle: '<path d="M3.5 6.5h3l9 11h4M3.5 17.5h3l9-11h4"/><path d="M17.5 3.5 20.5 6.5l-3 3M17.5 14.5l3 3-3 3"/>',

  // ── talk ─────────────────────────────────────────────────────────────────
  chat: '<path d="M20.5 12.5a7 7 0 0 1-7 7H9l-4.5 2.5 1-4.3a7 7 0 0 1 7.5-10.6 7 7 0 0 1 7.5 5.4z"/>',
  megaphone: '<path d="M4 10.5v3a2 2 0 0 0 2 2h1.5l9 4.5V4L7.5 8.5H6a2 2 0 0 0-2 2Z"/><path d="M7.5 8.5v7M20 10v4"/>',
  tv: '<rect x="3" y="7" width="18" height="12" rx="2"/><path d="M8.5 3.5 12 7l3.5-3.5"/>',
  signal: '<circle cx="12" cy="12" r="2"/><path d="M8.3 8.3a5.2 5.2 0 0 0 0 7.4M15.7 8.3a5.2 5.2 0 0 1 0 7.4M5.7 5.7a8.9 8.9 0 0 0 0 12.6M18.3 5.7a8.9 8.9 0 0 1 0 12.6"/>',

  // ── misc chrome ──────────────────────────────────────────────────────────
  ticket: '<path d="M3 9V6h18v3a3 3 0 0 0 0 6v3H3v-3a3 3 0 0 0 0-6Z"/><path d="M14.5 6.5v2M14.5 11v2M14.5 15.5v2"/>',
  tag: '<path d="M11 3H4v7l10 10 7-7L11 3Z"/><path d="M7.5 7.5h.01"/>',
  card: '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3 10h18"/>',
  pen: '<path d="M16.5 3.5 20.5 7.5 8 20H4v-4z"/><path d="M14 6l4 4"/>',
  phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/>',
  globe: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.3 2.4 3.5 5.4 3.5 8.5s-1.2 6.1-3.5 8.5c-2.3-2.4-3.5-5.4-3.5-8.5S9.7 5.9 12 3.5Z"/>',
  medical: '<rect x="3" y="7" width="18" height="12.5" rx="2"/><path d="M9 7V5h6v2M12 11v4.5M9.75 13.25h4.5"/>',
  snow: '<path d="M12 3v18M4.5 7.5l15 9M19.5 7.5l-15 9"/><path d="M9.5 4.8 12 7l2.5-2.2M9.5 19.2 12 17l2.5 2.2"/>',
  skull: '<path d="M5 11a7 7 0 0 1 14 0v3.5l-2 1V19H7v-3.5l-2-1z"/><circle cx="9.5" cy="11.5" r="1.6"/><circle cx="14.5" cy="11.5" r="1.6"/>',
  heartBreak: '<path d="M12 20S4 14.5 4 9.3A4.3 4.3 0 0 1 12 7a4.3 4.3 0 0 1 8 2.3C20 14.5 12 20 12 20Z"/><path d="M12 7l-2 4h4l-2 4"/>',
  star: '<path d="m12 3.5 2.6 5.5 6 .8-4.4 4.2 1.1 6-5.3-2.9-5.3 2.9 1.1-6L3.4 9.8l6-.8z"/>',
  plus: '<path d="M12 5.5v13M5.5 12h13"/>',
  arrowUp: '<path d="M12 19.5v-15M5.5 11 12 4.5l6.5 6.5"/>',
  arrowDown: '<path d="M12 4.5v15M5.5 13l6.5 6.5L18.5 13"/>',
  send: '<path d="M21 3 10.5 13.5M21 3l-6.8 18-3.7-7.5L3 10z"/>',
  trash: '<path d="M4.5 6.5h15M9.5 6.5V4h5v2.5M7 6.5l1 14h8l1-14"/>',
  gear: '<path d="M3.5 7.5h8.5M17 7.5h3.5M3.5 16.5h3.5M12 16.5h8.5"/><circle cx="14.5" cy="7.5" r="2.5"/><circle cx="9.5" cy="16.5" r="2.5"/>',
  pause: '<path d="M9 5.5v13M15 5.5v13"/>',
  dot: '<circle cx="12" cy="12" r="5" fill="currentColor" stroke="none"/>',
  bolt: '<path d="M13.5 2.5 5 13.5h6L10.5 21.5 19 10.5h-6z"/>',
  play: '<path d="M7.5 4.5 19 12 7.5 19.5z"/>',
  thumbUp: '<path d="M7 10.5 11 3a2.5 2.5 0 0 1 2.5 2.5V9h4.8a2 2 0 0 1 2 2.4l-1.3 6a2 2 0 0 1-2 1.6H7z"/><rect x="2.5" y="10.5" width="4.5" height="8.5" rx="1.2"/>',
  thumbDown: '<path d="M7 13.5 11 21a2.5 2.5 0 0 0 2.5-2.5V15h4.8a2 2 0 0 0 2-2.4l-1.3-6a2 2 0 0 0-2-1.6H7z"/><rect x="2.5" y="5" width="4.5" height="8.5" rx="1.2"/>',
  /* The toilet bowl: this league's name for last place, and a real fixture of
     the money board. An icon rather than 🚽 for the same reason as the rest —
     but it stays a toilet, because renaming the league's own joke was not
     what was asked for. */
  toiletBowl: '<path d="M6 3.5h3.5V9H19v1.5a7.5 7.5 0 0 1-7.5 7.5h-1A4.5 4.5 0 0 1 6 13.5z"/><path d="M9 18l-1 2.5h7L14 18"/>',
};

/* EMOJI -> ICON. One entry per emoji that appears in chrome position on a
 * member-site view. An emoji NOT in here is left exactly as it was — that is
 * the designed behaviour for prose, and the loud fallback for anything this
 * table has not caught up with yet. */
const EMOJI_MAP = {
  // money
  '💰': 'money', '💵': 'money', '💸': 'money', '🤑': 'money', '💲': 'money',
  '🏦': 'bank', '🏛': 'bank', '🏛️': 'bank',
  '🧾': 'receipt', '📒': 'ledger', '📊': 'chart', '🧮': 'calculator',
  // the game
  '🏈': 'football', '⚔️': 'versus', '⚔': 'versus',
  '🏆': 'trophy', '👑': 'crown', '🎖️': 'medal', '🥇': 'medal', '🥈': 'medal', '🥉': 'medal',
  '🏁': 'flagRace', '🎯': 'target', '🏹': 'target', '🔥': 'flame', '🎲': 'dice',
  // people
  '👥': 'users', '🧑': 'users', '🙋': 'hand', '🤝': 'handshake', '🪑': 'users',
  '🗳️': 'vote', '🗳': 'vote', '🛡️': 'shield', '🛡': 'shield',
  // signals
  '✅': 'checkCircle', '✔': 'check', '✔️': 'check', '☑️': 'check',
  '❌': 'x', '✖️': 'x',
  '⚠️': 'alert', '⚠': 'alert', '🚨': 'alert', '🚧': 'alert', '⛔': 'noEntry', '🚫': 'noEntry',
  '🔔': 'bell', '🔕': 'bell',
  '🔒': 'lock', '🔓': 'unlock', '🔑': 'key', '✋': 'hand', '👀': 'eye',
  // data
  '📈': 'trendUp', '📉': 'trendDown', '⬆️': 'arrowUp', '⬇️': 'arrowDown',
  '🔼': 'arrowUp', '🔽': 'arrowDown', '⬆': 'arrowUp', '⬇': 'arrowDown',
  '⚖️': 'scales', '⚖': 'scales',
  '📋': 'clipboard', '📇': 'list', '🗒️': 'list', '📝': 'pen', '✍️': 'pen',
  '📜': 'scroll', '📚': 'book', '📖': 'book', '🧭': 'compass',
  '🧠': 'brain', '🤖': 'cpu', '🔎': 'search', '🔍': 'search', '📐': 'ruler',
  // time
  '⏰': 'clock', '⏱': 'clock', '⏱️': 'clock', '🕓': 'clock',
  '⏳': 'hourglass', '📅': 'calendar', '🗓': 'calendar', '🗓️': 'calendar',
  '🔁': 'repeat', '🔄': 'repeat', '↩': 'undo', '↩️': 'undo', '↪️': 'undo',
  '🔀': 'shuffle', '⏸': 'pause', '⏹': 'pause',
  // talk
  '💬': 'chat', '🗣️': 'chat', '🗣': 'chat', '📣': 'megaphone', '📢': 'megaphone',
  '📺': 'tv', '📡': 'signal', '📼': 'tv',
  // misc
  '🎟️': 'ticket', '🎟': 'ticket', '🏷️': 'tag', '🃏': 'card', '📲': 'phone', '📞': 'phone',
  '🌐': 'globe', '🏥': 'medical', '🚑': 'medical', '🔨': 'gear', '🛠': 'gear', '⚙️': 'gear',
  '🥶': 'snow', '☠️': 'skull', '💀': 'skull', '💔': 'heartBreak',
  '⭐': 'star', '✨': 'star', '➕': 'plus', '📤': 'send', '🗑': 'trash', '🗑️': 'trash',
  '🟢': 'dot', '🔴': 'dot', '🟡': 'dot', '⚪': 'dot', '⬜': 'dot',
  '⚡': 'bolt', '▶': 'play', '▶️': 'play', '👍': 'thumbUp', '👎': 'thumbDown',
  '🚽': 'toiletBowl',
};

/* Names that read better than the icon key in a screen reader. Anything not
 * here falls back to the key with camelCase split, which is almost always
 * right ("trendUp" -> "trend up"). */
const LABELS = {
  checkCircle: 'done', noEntry: 'blocked', flagRace: 'race',
  cpu: 'model', dot: '', versus: 'versus', trendUp: 'up', trendDown: 'down',
};

function labelFor(name) {
  if (Object.prototype.hasOwnProperty.call(LABELS, name)) return LABELS[name];
  return name.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase();
}

/* Build one icon. Decorative by default: an icon beside a word that already
 * says "Money" must not make a screen reader say "money money". Pass
 * `label` (or `label: true`) only where the icon is the ONLY thing carrying
 * the meaning — an icon-only button. */
function icon(name, opts) {
  const o = opts || {};
  const d = D[name];
  if (!d) {
    icon.missing[name] = (icon.missing[name] || 0) + 1;
    return '';
  }
  const label = o.label === true ? labelFor(name) : (typeof o.label === 'string' ? o.label : null);
  const cls = 'ic' + (o.className ? ' ' + o.className : '');
  const a11y = label
    ? ` role="img" aria-label="${String(label).replace(/"/g, '&quot;')}"`
    : ' aria-hidden="true"';
  return '<svg class="' + cls + '" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    + ' stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"'
    + a11y + '>' + d + '</svg>';
}
icon.missing = Object.create(null);

/* The emoji a view still carries -> an icon, or null to leave it alone. */
function forEmoji(ch) {
  const name = EMOJI_MAP[ch];
  return name ? icon(name) : null;
}

module.exports = { icon, forEmoji, EMOJI_MAP, NAMES: Object.keys(D), LABELS, labelFor };
