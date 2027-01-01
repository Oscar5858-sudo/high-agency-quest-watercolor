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
      { type: "text", text: "Transcribe ONLY the exact words audible in this short clip verbatim. Nothing else." },
    ],
    store: false,
  });
  console.log(`${tag}: ${JSON.stringify(r.output_text?.trim())}`);
}
Promise.all(["chk_5072a", "chk_5072b", "chk_5095", "chk_5088a", "chk_5088b"].map(check));
