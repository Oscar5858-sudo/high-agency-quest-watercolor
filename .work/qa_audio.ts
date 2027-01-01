import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";
const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});
ai.interactions.create({
  model: "gemini-3.5-flash-lite",
  input: [
    { type: "audio", mime_type: "audio/mp3", data: fs.readFileSync("/tmp/final_qa.mp3").toString("base64") },
    { type: "text", text: "Audit this finished 14.8s short video soundtrack honestly like a senior film sound designer: 1) Transcribe every spoken phrase verbatim with timestamps. 2) Is ANY word awkwardly cut off, clipped, or drowned out by music? 3) How does the music mood, pacing, silence drop (~4.4-4.9s), axe thud (~9.2s), and ending chord feel?" },
  ],
  store: false,
}).then(r => console.log(r.output_text)).catch(console.error);
