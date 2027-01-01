import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";

const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});

const items = [
  { tag: "m5088_start", note: "IMG_5088 0.0-8.0s" },
  { tag: "m5088_end", note: "IMG_5088 71.0-83.5s (offsets relative to 0.0s of this slice)" },
  { tag: "m5072_head", note: "IMG_5072 28.5-33.2s" },
  { tag: "m5084_all", note: "IMG_5084 0.0-14.2s" },
  { tag: "m5082_all", note: "IMG_5082 2.0-13.5s" },
  { tag: "m5095_all", note: "IMG_5095 0.0-8.4s" },
  { tag: "m5096_all", note: "IMG_5096 0.0-7.5s" },
];

const input: any[] = [];
for (const it of items) {
  input.push({ type: "text", text: `--- SLICE ${it.tag} (${it.note}) ---` });
  input.push({ type: "audio", mime_type: "audio/mp3", data: fs.readFileSync(`/tmp/audio/${it.tag}.mp3`).toString("base64") });
}
input.push({
  type: "text",
  text: "Give EXACT verbatim words and sub-second timestamps [X.Xs - Y.Ys] relative to the start of EACH slice (NOT the original video). Flag every word clearly so we can edit speech without cutting any syllable. Be 100% honest — if a word is slurred or uncertain, put (?) next to it.",
});

ai.interactions.create({
  model: "gemini-3.5-flash-lite",
  input,
  store: false,
}).then(r => {
  console.log(r.output_text);
  fs.writeFileSync("/tmp/precision_ts.txt", r.output_text || "");
}).catch(console.error);
