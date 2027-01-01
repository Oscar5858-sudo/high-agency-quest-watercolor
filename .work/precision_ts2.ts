import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";

const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});

async function one(tag: string, note: string) {
  const r = await ai.interactions.create({
    model: "gemini-3.5-flash-lite",
    input: [
      { type: "audio", mime_type: "audio/mp3", data: fs.readFileSync(`/tmp/audio/${tag}.mp3`).toString("base64") },
      { type: "text", text: `Audio clip ${note}. Return ONLY a compact list of phrases with start-end seconds relative to 0.0s of this clip, verbatim words, no extra commentary.` },
    ],
    store: false,
  });
  console.log(`=== ${tag} (${note}) ===\n${r.output_text}\n`);
}

Promise.all([
  one("m5088_end", "IMG_5088 71.0-83.5s"),
  one("m5072_head", "IMG_5072 28.5-33.2s"),
  one("m5082_all", "IMG_5082 2.0-13.5s"),
  one("m5096_all", "IMG_5096 0.0-7.5s"),
]).catch(console.error);
