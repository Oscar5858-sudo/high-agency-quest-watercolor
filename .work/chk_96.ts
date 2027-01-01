import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";
const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});
async function check(tag: string) {
  const r = await ai.interactions.create({
    model: "gemini-3.5-flash-lite",
    input: [
      { type: "audio", mime_type: "audio/mp3", data: fs.readFileSync(`/tmp/audio/${tag}.mp3`).toString("base64") },
      { type: "text", text: "Exact verbatim words only (or [NO SPEECH]). No extra text." },
    ],
    store: false,
  });
  console.log(`${tag}: ${JSON.stringify(r.output_text?.trim())}`);
}
Promise.all(["p96_1", "p96_2", "p96_3", "p95_a", "p95_b"].map(check));
