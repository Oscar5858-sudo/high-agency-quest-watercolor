import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";
import path from "node:path";

const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});

const targets = ["IMG_5079.mp4", "IMG_5082.mp4", "IMG_5086.mp4", "IMG_5089.mp4", "IMG_5093.mp4", "IMG_5094.mp4"];

async function transcribeOne(name: string) {
  const mp3 = `/tmp/audio/${path.parse(name).name}.mp3`;
  const b64 = fs.readFileSync(mp3).toString("base64");
  const interaction = await ai.interactions.create({
    model: "gemini-helium",
    input: [
      { type: "audio", mime_type: "audio/mp3", data: b64 },
      { type: "text", text: "Transcribe EVERY clearly audible spoken word VERBATIM with approximate [MM:SS-MM:SS] timestamps. Note distinctive real sounds (laughter, axe thud, crowd, footsteps, music, etc.) with timestamps. If no clear speech, write [NO SPEECH]. Never invent words." },
    ],
    generation_config: { thinking_level: "minimal" },
    store: false,
  });
  console.log(`=== ${name} ===\n${(interaction.output_text || "").trim()}\n`);
}

Promise.all(targets.map(transcribeOne)).catch(console.error);
