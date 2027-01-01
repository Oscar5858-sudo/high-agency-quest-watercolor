import { GoogleGenAI } from "@google/genai";
import fs from "node:fs";

const ai = new GoogleGenAI({
  apiKey: process.env.GEMINI_API_KEY,
  httpOptions: { headers: { "User-Agent": "aistudio-build" } },
});

async function runBatch(names: string[], label: string) {
  const input: any[] = [];
  for (const n of names) {
    input.push({ type: "text", text: `--- CLIP: ${n}.mp4 ---` });
    input.push({
      type: "audio",
      mime_type: "audio/mp3",
      data: fs.readFileSync(`/tmp/audio/${n}.mp3`).toString("base64"),
    });
  }
  input.push({
    type: "text",
    text: "For EACH clip labeled above, transcribe EVERY clearly audible spoken word VERBATIM with approximate [MM:SS-MM:SS] timestamps relative to the start of THAT clip. Also note distinctive real sounds (laughter, axe thud, rain, bus beep, footsteps, applause, chatter, silence, room music). If no clear speech, write [NO SPEECH]. Never invent or guess unclear words. Output clearly separated by clip name.",
  });
  const interaction = await ai.interactions.create({
    model: "gemini-helium",
    input,
    generation_config: { thinking_level: "low" },
    store: false,
  });
  const txt = (interaction.output_text || "").trim();
  console.log(`\n========== ${label} ==========\n${txt}`);
  fs.writeFileSync(`/tmp/transcripts_${label}.txt`, txt);
}

async function main() {
  // 2 calls total (well under 5 RPM!)
  await runBatch(["IMG_5086", "IMG_5088", "IMG_5089", "IMG_5093", "IMG_5094", "VID_20261227_000912"], "batchA");
  await runBatch(["IMG_5079", "IMG_5082", "IMG_5095", "IMG_5096", "IMG_5097", "IMG_5098"], "batchB");
}
main().catch(console.error);
