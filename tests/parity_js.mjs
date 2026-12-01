// node parity_js.mjs cases.json out.json -- runs layout_core.js on each case (used by test_parity.py)
import fs from "fs";
import crypto from "crypto";
import * as L from "../web/js/layout_core.js";
const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const sha = a => crypto.createHash("sha256").update(Buffer.from(a)).digest("hex");
const out = cases.map(({ config, gutter }) => {
  const errors = L.validate(config);
  const r = { errors };
  if (!errors.length) {
    r.prompt = L.generatePrompt(config);
    const m = L.layoutMaps(config, gutter);
    r.maps = [sha(m.outside), sha(m.gutter), sha(m.shared)];
    r.stats = m.stats;
    r.roundtrip = L.generatePrompt(L.configFromPrompt(r.prompt)) === r.prompt;
  }
  return r;
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
