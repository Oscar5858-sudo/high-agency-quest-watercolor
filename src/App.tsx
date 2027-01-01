import React, { useState } from "react";
import {
  ArrowDownToLine,
  ArrowUpRight,
  Check,
  Copy,
  Maximize2,
  Printer,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";

type EditionKey = "clay" | "watercolor";

interface EditionConfig {
  key: EditionKey;
  tabLabel: string;
  title: string;
  subtitle: string;
  caption: string;
  description: React.ReactNode;
  previewSrc: string;
  previewAlt: string;
  pdfHref: string;
  pdfName: string;
  bleedHref: string;
  bleedName: string;
  png300Href: string;
  png300Name: string;
  svgHref: string;
  svgName: string;
  formatsSummary: string;
}

const EDITIONS: Record<EditionKey, EditionConfig> = {
  clay: {
    key: "clay",
    tabLabel: "4-Seasons Clay (Final)",
    title: "The High Agency Quest Map",
    subtitle: "Four-Seasons Growing-Tree Clay Edition",
    caption: "Fig. 1 — Four-Seasons Growing-Tree Clay Edition, 18 × 24 in (5400×7200 plate)",
    description: (
      <>
        A vertical four-seasons climb from winter{" "}
        <strong className="font-semibold text-[#5B6870]">Stuck Swamp</strong> through
        spring blossom and summer apples to a golden autumn hill crowned by{" "}
        <strong className="font-semibold text-[#B84A2D]">Do-It Castle</strong>. One
        signature tree grows in six clearly separated stages beside the empty path,
        paired with crisp vector{" "}
        <strong className="font-semibold text-[#2B1F14]">Fredoka &amp; Nunito</strong>{" "}
        typography on carved-wood signboards.
      </>
    ),
    previewSrc: "./clay-edition/high-agency-quest-clay-preview.png",
    previewAlt:
      "The High Agency Quest Map — 4-Seasons Growing-Tree Clay Edition 18×24 print poster",
    pdfHref: "./clay-edition/high-agency-quest-clay-18x24.pdf",
    pdfName: "high-agency-quest-clay-18x24.pdf",
    bleedHref: "./clay-edition/high-agency-quest-clay-18x24-bleed.pdf",
    bleedName: "high-agency-quest-clay-18x24-bleed.pdf",
    png300Href: "./clay-edition/high-agency-quest-clay-18x24-300dpi.png",
    png300Name: "high-agency-quest-clay-18x24-300dpi.png",
    svgHref: "./clay-edition/high-agency-quest-clay-editable.svg",
    svgName: "high-agency-quest-clay-editable.svg",
    formatsSummary: "Vector-Text PDF · Bleed PDF · PNG · SVG",
  },
  watercolor: {
    key: "watercolor",
    tabLabel: "Watercolor Atlas",
    title: "The High Agency Quest Map",
    subtitle: "Watercolor Atlas Edition for Kids",
    caption: "Fig. 2 — Watercolor Atlas Edition, 18 × 24 in (3000×4018 source, ~167 DPI)",
    description: (
      <>
        A sunlit, storybook-illustrated wall map designed to help kids travel from{" "}
        <strong className="font-semibold text-[#3C6640]">Stuck Swamp</strong> to{" "}
        <strong className="font-semibold text-[#B84A2D]">Do-It Castle</strong>, one
        brave step at a time. Headlines, plaques, medallions, and icons are set in
        vector artwork with embedded fonts; the bonus raster source artwork is{" "}
        <strong className="font-semibold text-[#2B1F14]">3000 × 4018 px</strong>{" "}
        (~167 DPI at 18 × 24 in, not native 300 DPI).
      </>
    ),
    previewSrc: "./downloads/high-agency-quest-preview.png",
    previewAlt:
      "The High Agency Quest Map — Watercolor Atlas Edition 18×24 print poster",
    pdfHref: "./downloads/high-agency-quest-18x24.pdf",
    pdfName: "high-agency-quest-18x24.pdf",
    bleedHref: "./downloads/high-agency-quest-18x24-bleed.pdf",
    bleedName: "high-agency-quest-18x24-bleed.pdf",
    png300Href: "./downloads/high-agency-quest-18x24-300dpi.png",
    png300Name: "high-agency-quest-18x24-300dpi.png",
    svgHref: "./downloads/high-agency-quest-watercolor.svg",
    svgName: "high-agency-quest-watercolor.svg",
    formatsSummary: "Vector-Text PDF · Bleed PDF · PNG · SVG",
  },
};

const CLAIM_TEXT = `The High Agency Quest Map for Kids — Four-Seasons Growing-Tree Clay Edition (POIDH Bounty #1650)

A print-ready 18×24-inch reimagining of the original High Agency Quest Map built around one memorable visual story: a vertical four-seasons climb from misty winter Stuck Swamp at the bottom, through early spring sprouts, pink spring blossoms, lush summer green, and high-summer red apples, up to a golden autumn sunset hill crowned by DO-IT CASTLE. One signature tree grows across six unobstructed stages beside an empty winding path.

Why this edition stands out:
• Clear thumbnail-to-wall hierarchy: golden castle halo, crimson "I can make things happen." banner, and six ascending tree stages with zero sign or prop collisions
• Carved-wood vector signboards with subtle bevels, brass corner rivets, and seasonal emblems (snowflake, sprout, blossom, sun, apple, golden leaf)
• Subtle drifting seasonal atmosphere (snowflakes kept clear of the hero, pink petals, rising autumn leaves)
• Exact verbatim steps and wording preserved from the original #1583 Quest Map

Key Deliverables (26 files in the master ZIP, plus free bonus Watercolor Atlas Edition & 13 separate clay PNGs):
• Final 18×24 in PDF (1296×1728 pt) with 5400×7200 plate and embedded Fredoka & Nunito vector typography (6.63 MB)
• Print-shop 18.25×24.25 in PDF with 5476×7276 plate, 0.125" bleed, and crop marks (6.72 MB)
• 5400×7200 px output PNG (8-bit sRGB, 24.2 MB)
• Editable layered SVG source (0.83 MB) & 1200×630 Open Graph card (0.49 MB)
• 12 transparent 3D-style clay cutouts (1600 px on long edge) + tree-free background (1500×2000 px) — 20.1 MB pack

Honest Technical Note:
All typography, signboards, banners, emblems, and speech bubble are crisp vector layers. In the Clay Edition, the embedded PDF plate container is 5400×7200 px (5476×7276 bleed), while native AI-generated clay sources are lower-resolution and upscaled (background 896×1200 → ~50 DPI native, castle ~147, hero ~189, frog ~178, tree1–6 ~97–145 DPI). In the bonus Watercolor Atlas Edition, the embedded raster source is 3000×4018 px (~167 DPI at 18×24 in) — it is NOT native 300 DPI. No Blender .blend source files are included.

Attribution (CC BY 4.0):
• Inspired by "High Agency" by George Mack — https://www.highagency.com/
• Adapted from The High Agency Quest Map (#1583 winner) by webski101 — https://high-agency-quest.vercel.app/
• Licensed under Creative Commons Attribution 4.0 International — https://creativecommons.org/licenses/by/4.0/`;

interface DownloadItem {
  id: string;
  label: string;
  spec: string;
  useCase: string;
  href: string;
  filename: string;
  size: string;
  primary?: boolean;
  group?: "bundle" | "clay" | "watercolor";
}

const DOWNLOADS: DownloadItem[] = [
  {
    id: "all-zip",
    label: "Complete Deliverables ZIP (All 26 Files)",
    spec: "Clay Edition (6) + Watercolor Atlas (6) + 13 Clay PNGs + README",
    useCase: "One-tap full bundle — every final file neatly organized in folders",
    href: "./downloads/high-agency-quest-ALL-deliverables.zip",
    filename: "high-agency-quest-ALL-deliverables.zip",
    size: "81.54 MB",
    primary: true,
    group: "bundle",
  },
  {
    id: "clay-pdf-trim",
    label: "Clay Edition — Print-Ready Poster PDF",
    spec: "18 × 24 in · 5400×7200 Plate + Embedded Fredoka & Nunito Vector Text",
    useCase: "Final winning edition — recommended for home framing & print shops",
    href: "./clay-edition/high-agency-quest-clay-18x24.pdf",
    filename: "high-agency-quest-clay-18x24.pdf",
    size: "6.63 MB",
    group: "clay",
  },
  {
    id: "clay-pdf-bleed",
    label: "Clay Edition — Print-Shop PDF with Bleed",
    spec: "18.25 × 24.25 in · 5476×7276 Plate · 0.125″ Bleed + Crop Marks",
    useCase: "Best for professional edge-to-edge trimming",
    href: "./clay-edition/high-agency-quest-clay-18x24-bleed.pdf",
    filename: "high-agency-quest-clay-18x24-bleed.pdf",
    size: "6.72 MB",
    group: "clay",
  },
  {
    id: "clay-png-300",
    label: "Clay Edition — 5400×7200 px Poster PNG",
    spec: "5400 × 7200 px · 8-bit sRGB (upscaled AI plate + vector text)",
    useCase: "Direct raster print upload & high-res archiving",
    href: "./clay-edition/high-agency-quest-clay-18x24-300dpi.png",
    filename: "high-agency-quest-clay-18x24-300dpi.png",
    size: "24.2 MB",
    group: "clay",
  },
  {
    id: "clay-svg",
    label: "Clay Edition — Editable Layered SVG",
    spec: "1296 × 1728 viewBox · Live Text & Carved-Wood Layers",
    useCase: "Translate, remix, or tweak in Illustrator, Inkscape, or Figma",
    href: "./clay-edition/high-agency-quest-clay-editable.svg",
    filename: "high-agency-quest-clay-editable.svg",
    size: "0.83 MB",
    group: "clay",
  },
  {
    id: "clay-preview",
    label: "Clay Edition — Web & Claim Preview PNG",
    spec: "1500 × 2000 px · Full Poster with All Text & Signs",
    useCase: "Fast download for sharing or POIDH claim image upload",
    href: "./clay-edition/high-agency-quest-clay-preview.png",
    filename: "high-agency-quest-clay-preview.png",
    size: "3.32 MB",
    group: "clay",
  },
  {
    id: "clay-og",
    label: "Clay Edition — Open Graph Social Card",
    spec: "1200 × 630 px · PNG",
    useCase: "Custom share preview referencing poidh bounty #1650",
    href: "./clay-edition/og-clay.png",
    filename: "og-clay.png",
    size: "0.49 MB",
    group: "clay",
  },
  {
    id: "clay-zip",
    label: "3D Clay Assets Pack Only (ZIP)",
    spec: "12 Transparent PNGs (1600px long edge) + Background (1500×2000)",
    useCase: "Separate clay castle, 6 tree stages, hero, frog, mountain, magnifier & ABC blocks",
    href: "./clay-assets/clay-poster-assets-pack.zip",
    filename: "clay-poster-assets-pack.zip",
    size: "20.1 MB",
    group: "clay",
  },
  {
    id: "pdf-trim",
    label: "Watercolor Atlas — Print-Ready PDF",
    spec: "18 × 24 in · 3000×4018 source (~167 DPI) + Vector Text",
    useCase: "Bonus watercolor edition for framing",
    href: "./downloads/high-agency-quest-18x24.pdf",
    filename: "high-agency-quest-18x24.pdf",
    size: "2.52 MB",
    group: "watercolor",
  },
  {
    id: "pdf-bleed",
    label: "Watercolor Atlas — Bleed PDF",
    spec: "18.25 × 24.25 in · 0.125″ Bleed · 3000×4018 source (~167 DPI)",
    useCase: "Edge-to-edge print-shop sheet",
    href: "./downloads/high-agency-quest-18x24-bleed.pdf",
    filename: "high-agency-quest-18x24-bleed.pdf",
    size: "2.52 MB",
    group: "watercolor",
  },
  {
    id: "png-300",
    label: "Watercolor Atlas — 5400×7200 Output PNG",
    spec: "5400 × 7200 px output · from 3000×4018 source (~167 DPI)",
    useCase: "Direct raster print upload",
    href: "./downloads/high-agency-quest-18x24-300dpi.png",
    filename: "high-agency-quest-18x24-300dpi.png",
    size: "13.66 MB",
    group: "watercolor",
  },
  {
    id: "svg-source",
    label: "Watercolor Atlas — Editable SVG",
    spec: "1296 × 1728 viewBox · Organized Layers",
    useCase: "Editable vector source for remixing",
    href: "./downloads/high-agency-quest-watercolor.svg",
    filename: "high-agency-quest-watercolor.svg",
    size: "0.88 MB",
    group: "watercolor",
  },
];

const CLAY_ASSETS = [
  { file: "castle.png", size: "1342×1600" },
  { file: "tree1.png", size: "1313×1600" },
  { file: "tree2.png", size: "1560×1600" },
  { file: "tree3.png", size: "1363×1600" },
  { file: "tree4.png", size: "1186×1600" },
  { file: "tree5.png", size: "1442×1600" },
  { file: "tree6.png", size: "1409×1600" },
  { file: "hero.png", size: "1094×1600" },
  { file: "frog.png", size: "1600×1130" },
  { file: "mountain.png", size: "1419×1600" },
  { file: "magnifier.png", size: "1373×1600" },
  { file: "blocks.png", size: "1600×1569" },
  { file: "background.png", size: "1500×2000" },
];

const QUEST_STEPS = [
  {
    n: "01",
    color: "#C85A47",
    title: "What's REALLY stopping me?",
    note: "Some walls are just paper. Poke them.",
  },
  {
    n: "02",
    color: "#CE7B32",
    title: "Try one tiny step NOW!",
    note: "Small moves beat big waiting.",
  },
  {
    n: "03",
    color: "#C99A2E",
    title: "Hard isn't impossible",
    note: "Ask: what would need to change?",
  },
  {
    n: "04",
    color: "#5A8B4F",
    title: "Oops = clues",
    note: "Every mistake teaches you something.",
  },
  {
    n: "05",
    color: "#427791",
    title: "Grown-ups are figuring it out too",
    note: "Nobody has it all solved. You can build things too!",
  },
  {
    n: "06",
    color: "#6E5887",
    title: "Ask for help, then keep going",
    note: "Asking is a power move.",
  },
];

export default function App() {
  const [edition, setEdition] = useState<EditionKey>("clay");
  const [viewerOpen, setViewerOpen] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [copied, setCopied] = useState(false);

  const active = EDITIONS[edition];

  const handleCopyClaim = async () => {
    try {
      await navigator.clipboard.writeText(CLAIM_TEXT);
      setCopied(true);
      setTimeout(() => setCopied(false), 2400);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = CLAIM_TEXT;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      setCopied(true);
      setTimeout(() => setCopied(false), 2400);
    }
  };

  const openViewer = () => {
    setZoom(1);
    setViewerOpen(true);
  };

  return (
    <div className="min-h-screen bg-[#FBF7F0] text-[#2B1F14]">
      {/* Top Archival Navigation Bar */}
      <header className="sticky top-0 z-30 border-b border-[#DDD2C1] bg-[#FBF7F0]/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <a
            href="#top"
            className="font-serif text-lg font-bold tracking-tight text-[#2B1F14] sm:text-xl whitespace-nowrap"
          >
            High Agency Quest
          </a>

          <nav className="hidden items-center gap-7 text-xs font-semibold uppercase tracking-[0.14em] text-[#6B5642] md:flex">
            <a href="#downloads" className="transition-colors hover:text-[#2B1F14]">
              Downloads
            </a>
            <a href="#journey" className="transition-colors hover:text-[#2B1F14]">
              Six Steps
            </a>
            <a href="#printing" className="transition-colors hover:text-[#2B1F14]">
              Printing
            </a>
            <a href="#credits" className="transition-colors hover:text-[#2B1F14]">
              Attribution
            </a>
          </nav>

          <a
            href={active.pdfHref}
            download={active.pdfName}
            className="inline-flex items-center gap-2 rounded-md bg-[#B84A2D] px-3.5 py-2 text-xs font-semibold tracking-wide text-[#FFF9F0] transition-colors hover:bg-[#9D3B22] sm:px-4 whitespace-nowrap"
          >
            <ArrowDownToLine className="h-3.5 w-3.5" />
            <span>Download PDF</span>
          </a>
        </div>
      </header>

      <main id="top">
        {/* Museum-Grade Hero Showcase */}
        <section className="mx-auto max-w-6xl px-4 pb-16 pt-10 sm:px-6 sm:pt-14 lg:px-8 lg:pb-24">
          <div className="grid grid-cols-1 items-start gap-10 lg:grid-cols-12 lg:gap-14">
            {/* Poster Artwork Viewer */}
            <div className="lg:col-span-7">
              <div className="mb-4 flex items-center gap-6 border-b border-[#DDD2C1]">
                {(["clay", "watercolor"] as EditionKey[]).map((key) => {
                  const isActive = edition === key;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setEdition(key)}
                      className={`-mb-px border-b-2 pb-2.5 text-xs font-bold uppercase tracking-[0.14em] transition-colors ${
                        isActive
                          ? "border-[#B84A2D] text-[#2B1F14]"
                          : "border-transparent text-[#8B735B] hover:text-[#2B1F14]"
                      }`}
                    >
                      {EDITIONS[key].tabLabel}
                    </button>
                  );
                })}
              </div>

              <div className="relative mx-auto max-w-xl bg-[#EFE8DA] p-4 sm:p-7">
                <button
                  type="button"
                  onClick={openViewer}
                  className="group block w-full cursor-zoom-in focus:outline-none"
                  aria-label="Open full-resolution poster inspection view"
                >
                  <img
                    src={active.previewSrc}
                    alt={active.previewAlt}
                    className="block h-auto w-full shadow-[0_18px_48px_-16px_rgba(43,31,20,0.34)] transition-transform duration-300 group-hover:scale-[1.006]"
                  />
                </button>
                <div className="mt-4 flex items-center justify-between gap-4 border-t border-[#D8CCBA] pt-3 text-xs text-[#6B5642]">
                  <span className="font-editorial italic">{active.caption}</span>
                  <button
                    type="button"
                    onClick={openViewer}
                    className="inline-flex shrink-0 items-center gap-1.5 font-semibold uppercase tracking-[0.12em] text-[#2B1F14] transition-colors hover:text-[#B84A2D]"
                  >
                    <Maximize2 className="h-3.5 w-3.5" />
                    Inspect
                  </button>
                </div>
              </div>
            </div>

            {/* Editorial Title, Accession Metadata & Primary Actions */}
            <div className="flex flex-col lg:col-span-5 lg:pt-10">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#9D3B26]">
                POIDH Bounty #1650 · Free Printable Edition
              </p>

              <h1 className="mt-4 font-serif text-4xl font-extrabold leading-[1.06] tracking-tight text-[#2B1F14] sm:text-5xl">
                {active.title}
              </h1>

              <p className="mt-3 font-editorial text-xl italic text-[#5D4837]">
                {active.subtitle}
              </p>

              <div className="my-7 border-t border-[#DDD2C1]" />

              <p className="max-w-prose text-[15px] leading-relaxed text-[#473729]">
                {active.description}
              </p>

              {/* Accession Definition List (Zero-pill hairline rows) */}
              <dl className="mt-7 divide-y divide-[#E3D9C9] border-y border-[#E3D9C9] text-sm">
                <div className="flex justify-between gap-4 py-3">
                  <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-[#7A6652]">
                    Trim Size
                  </dt>
                  <dd className="font-medium text-[#2B1F14]">
                    18 × 24 in (45.7 × 61.0 cm)
                  </dd>
                </div>
                <div className="flex justify-between gap-4 py-3">
                  <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-[#7A6652]">
                    Resolution
                  </dt>
                  <dd className="text-right font-medium text-[#2B1F14]">
                    {edition === "clay"
                      ? "5400 × 7200 px plate (upscaled AI + vector text)"
                      : "3000 × 4018 px source (~167 DPI at 18×24 in)"}
                  </dd>
                </div>
                <div className="flex justify-between gap-4 py-3">
                  <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-[#7A6652]">
                    Formats
                  </dt>
                  <dd className="font-medium text-[#2B1F14]">{active.formatsSummary}</dd>
                </div>
                <div className="flex justify-between gap-4 py-3">
                  <dt className="text-xs font-semibold uppercase tracking-[0.12em] text-[#7A6652]">
                    License
                  </dt>
                  <dd className="font-medium text-[#2B1F14]">CC BY 4.0 (Free to Share)</dd>
                </div>
              </dl>

              {/* Primary CTAs */}
              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <a
                  href="./downloads/high-agency-quest-ALL-deliverables.zip"
                  download="high-agency-quest-ALL-deliverables.zip"
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-md bg-[#B84A2D] px-5 py-3.5 text-sm font-semibold text-[#FFF9F0] transition-colors hover:bg-[#9D3B22]"
                >
                  <ArrowDownToLine className="h-4 w-4" />
                  All 26 Files (.ZIP)
                </a>
                <a
                  href={active.pdfHref}
                  download={active.pdfName}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-md border border-[#C6B59C] bg-[#FDF9F2] px-5 py-3.5 text-sm font-semibold text-[#2B1F14] transition-colors hover:border-[#8D765B] hover:bg-[#F3ECE0]"
                >
                  <ArrowDownToLine className="h-4 w-4" />
                  18×24 Print PDF
                </a>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-[#6B5642]">
                <a
                  href={active.bleedHref}
                  download={active.bleedName}
                  className="underline decoration-[#C6B59C] underline-offset-4 transition-colors hover:text-[#2B1F14]"
                >
                  Download 0.125″ bleed PDF
                </a>
                <a
                  href={active.svgHref}
                  download={active.svgName}
                  className="underline decoration-[#C6B59C] underline-offset-4 transition-colors hover:text-[#2B1F14]"
                >
                  Editable SVG source
                </a>
                <button
                  type="button"
                  onClick={openViewer}
                  className="underline decoration-[#C6B59C] underline-offset-4 transition-colors hover:text-[#2B1F14]"
                >
                  Zoom &amp; inspect details
                </button>
              </div>
            </div>
          </div>
        </section>

        {/* Free Download Catalogue */}
        <section
          id="downloads"
          className="border-t border-[#DDD2C1] bg-[#F5EFE3] py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                01 · Free Print Archive
              </p>
              <h2 className="mt-2 font-serif text-3xl font-bold tracking-tight text-[#2B1F14] sm:text-4xl">
                Every file you need to print, frame, or remix
              </h2>
              <p className="mt-3 text-[15px] leading-relaxed text-[#524031]">
                No accounts, watermarks, or paywalls. Tap any file below to download
                directly to your phone or computer.
              </p>
              <p className="mt-3 border-l-2 border-[#B84A2D] pl-3 text-xs leading-relaxed text-[#5C4A39]">
                <strong>Honest DPI note:</strong> Clay Edition PDFs contain a
                5400 × 7200 px plate (5476 × 7276 with bleed), but native AI clay
                sources are lower-resolution and upscaled (vector text and signs
                remain sharp). The bonus Watercolor Atlas source is 3000 × 4018 px
                (~167 DPI at print size — not native 300 DPI).
              </p>
            </div>

            <div className="mt-10 divide-y divide-[#D8CCBA] border-y border-[#D8CCBA]">
              {DOWNLOADS.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-col justify-between gap-4 py-5 sm:flex-row sm:items-center sm:gap-6"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                      <h3 className="font-serif text-lg font-bold text-[#2B1F14]">
                        {item.label}
                      </h3>
                      <span className="text-xs font-semibold uppercase tracking-[0.1em] text-[#8B735B]">
                        {item.size}
                      </span>
                    </div>
                    <p className="mt-1 text-xs font-medium uppercase tracking-[0.08em] text-[#5C4A39]">
                      {item.spec}
                    </p>
                    <p className="mt-1 text-sm text-[#6B5642]">{item.useCase}</p>
                  </div>

                  <a
                    href={item.href}
                    download={item.filename}
                    className={
                      item.primary
                        ? "inline-flex shrink-0 items-center justify-center gap-2 rounded-md bg-[#B84A2D] px-4 py-2.5 text-sm font-semibold text-[#FFF9F0] transition-colors hover:bg-[#9D3B22]"
                        : "inline-flex shrink-0 items-center justify-center gap-2 rounded-md border border-[#C6B59C] bg-[#FBF7F0] px-4 py-2.5 text-sm font-semibold text-[#2B1F14] transition-colors hover:border-[#8D765B] hover:bg-[#EFE8DA]"
                    }
                  >
                    <ArrowDownToLine className="h-4 w-4" />
                    Download
                  </a>
                </div>
              ))}
            </div>

            {/* Individual 3D Clay Transparent Assets Grid */}
            <div className="mt-14">
              <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#D8CCBA] pb-4">
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                    Separate 3D Clay PNG Assets (1500–2000px)
                  </p>
                  <h3 className="mt-1 font-serif text-2xl font-bold text-[#2B1F14]">
                    12 transparent cutouts + full-bleed background
                  </h3>
                </div>
                <a
                  href="./clay-assets/clay-poster-assets-pack.zip"
                  download="clay-poster-assets-pack.zip"
                  className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.12em] text-[#B84A2D] hover:underline"
                >
                  <ArrowDownToLine className="h-3.5 w-3.5" />
                  Clay Pack (.ZIP · 20.1 MB)
                </a>
              </div>

              <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
                {CLAY_ASSETS.map((asset) => (
                  <a
                    key={asset.file}
                    href={`./clay-assets/${asset.file}`}
                    download={asset.file}
                    className="group flex flex-col border border-[#D8CCBA] bg-[#FBF7F0] p-3 transition-colors hover:border-[#8D765B]"
                  >
                    <div
                      className="flex aspect-square items-center justify-center overflow-hidden p-2"
                      style={
                        asset.file !== "background.png"
                          ? {
                              backgroundImage:
                                "linear-gradient(45deg, #EAE3D5 25%, transparent 25%), linear-gradient(-45deg, #EAE3D5 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #EAE3D5 75%), linear-gradient(-45deg, transparent 75%, #EAE3D5 75%)",
                              backgroundSize: "16px 16px",
                              backgroundPosition: "0 0, 0 8px, 8px -8px, -8px 0px",
                            }
                          : undefined
                      }
                    >
                      <img
                        src={`./clay-assets/${asset.file}`}
                        alt={asset.file}
                        referrerPolicy="no-referrer"
                        className="max-h-full max-w-full object-contain transition-transform duration-200 group-hover:scale-105"
                      />
                    </div>
                    <div className="mt-2.5 flex items-center justify-between gap-2 text-[11px]">
                      <span className="truncate font-semibold text-[#2B1F14]">
                        {asset.file}
                      </span>
                      <span className="shrink-0 text-[#8B735B]">{asset.size}</span>
                    </div>
                  </a>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* The Six Brave Steps Companion Reading */}
        <section id="journey" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="grid grid-cols-1 gap-12 lg:grid-cols-12">
            <div className="lg:col-span-4">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                02 · Core Message Preserved
              </p>
              <h2 className="mt-2 font-serif text-3xl font-bold tracking-tight text-[#2B1F14]">
                Six brave steps from Stuck to Doing
              </h2>
              <p className="mt-4 font-editorial text-lg italic leading-relaxed text-[#5D4837]">
                “I can make things happen.”
              </p>
              <p className="mt-4 text-sm leading-relaxed text-[#5C4A39]">
                Every headline and reminder from the original winning High Agency Quest
                Map by webski101 is preserved verbatim—starting at the four wooden signs
                in Stuck Swamp and climbing across the stone bridge to Do-It Castle.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-x-10 gap-y-8 sm:grid-cols-2 lg:col-span-8">
              {QUEST_STEPS.map((step) => (
                <article
                  key={step.n}
                  className="border-t border-[#DDD2C1] pt-5"
                >
                  <div className="flex items-center gap-3">
                    <span
                      className="inline-flex h-7 w-7 items-center justify-center rounded-full font-serif text-xs font-bold text-[#FFFBF2]"
                      style={{ backgroundColor: step.color }}
                    >
                      {Number(step.n)}
                    </span>
                    <span className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#8B735B]">
                      Step {step.n}
                    </span>
                  </div>
                  <h3 className="mt-3 font-serif text-xl font-bold leading-snug text-[#2B1F14]">
                    {step.title}
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#5C4A39]">
                    {step.note}
                  </p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Printing Guide */}
        <section
          id="printing"
          className="border-t border-[#DDD2C1] bg-[#F5EFE3] py-16 sm:py-20"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
            <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
              <div className="lg:col-span-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                  03 · Print Guide
                </p>
                <h2 className="mt-2 flex items-center gap-2.5 font-serif text-3xl font-bold tracking-tight text-[#2B1F14]">
                  <Printer className="h-6 w-6 text-[#B84A2D]" />
                  Best Print Results
                </h2>
              </div>

              <div className="grid grid-cols-1 gap-8 sm:grid-cols-3 lg:col-span-8">
                <div className="border-t border-[#CFC2AE] pt-4">
                  <h3 className="font-serif text-lg font-bold text-[#2B1F14]">
                    Paper Stock
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#524031]">
                    Choose heavy <strong>matte</strong> poster paper (170–220 gsm) or
                    textured cotton rag. Matte preserves the warm storybook watercolor
                    feel with zero glare on a bedroom wall.
                  </p>
                </div>
                <div className="border-t border-[#CFC2AE] pt-4">
                  <h3 className="font-serif text-lg font-bold text-[#2B1F14]">
                    Which PDF?
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#524031]">
                    Use the standard <strong>18 × 24 in PDF</strong> for framing or
                    office stores. Use the <strong>0.125″ bleed PDF</strong> when a
                    print shop trims sheets edge-to-edge with crop marks.
                  </p>
                </div>
                <div className="border-t border-[#CFC2AE] pt-4">
                  <h3 className="font-serif text-lg font-bold text-[#2B1F14]">
                    Scale Setting
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#524031]">
                    Print at <strong>100% Actual Size</strong> (disable “Fit to
                    Page”) to preserve exact 18 × 24-inch geometry. An oak or walnut
                    frame complements the archival cream mat border beautifully.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Credits, CC BY 4.0 Attribution & Ready-to-Copy POIDH #1650 Claim */}
        <section id="credits" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="grid grid-cols-1 gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                04 · Attribution & License
              </p>
              <h2 className="mt-2 font-serif text-3xl font-bold tracking-tight text-[#2B1F14]">
                Built openly under CC BY 4.0
              </h2>
              <p className="mt-4 max-w-prose text-sm leading-relaxed text-[#524031]">
                This edition is an adaptation and print-ready upscale created for{" "}
                <strong>poidh bounty #1650</strong> on Base. You are free to print,
                hang, teach with, translate, and remix these files as long as you keep
                attribution intact.
              </p>

              <ul className="mt-7 divide-y divide-[#E3D9C9] border-y border-[#E3D9C9] text-sm">
                <li className="flex items-center justify-between gap-4 py-3.5">
                  <div>
                    <p className="font-semibold text-[#2B1F14]">
                      High Agency — George Mack
                    </p>
                    <p className="text-xs text-[#6B5642]">
                      Original concept & essay inspiring the map
                    </p>
                  </div>
                  <a
                    href="https://www.highagency.com/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold uppercase tracking-[0.1em] text-[#B84A2D] hover:underline"
                  >
                    highagency.com
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </li>
                <li className="flex items-center justify-between gap-4 py-3.5">
                  <div>
                    <p className="font-semibold text-[#2B1F14]">
                      The High Agency Quest Map — webski101
                    </p>
                    <p className="text-xs text-[#6B5642]">
                      Original winning poster for POIDH Bounty #1583
                    </p>
                  </div>
                  <a
                    href="https://high-agency-quest.vercel.app/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold uppercase tracking-[0.1em] text-[#B84A2D] hover:underline"
                  >
                    Original Site
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </li>
                <li className="flex items-center justify-between gap-4 py-3.5">
                  <div>
                    <p className="font-semibold text-[#2B1F14]">
                      Creative Commons License
                    </p>
                    <p className="text-xs text-[#6B5642]">
                      Attribution 4.0 International (CC BY 4.0)
                    </p>
                  </div>
                  <a
                    href="https://creativecommons.org/licenses/by/4.0/"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold uppercase tracking-[0.1em] text-[#B84A2D] hover:underline"
                  >
                    License
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </li>
              </ul>
            </div>

            {/* Ready-to-copy Claim Description */}
            <div className="lg:col-span-6">
              <div className="flex items-end justify-between gap-4">
                <div>
                  <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#7A6652]">
                    POIDH #1650 Claim Text
                  </p>
                  <h3 className="mt-2 font-serif text-2xl font-bold text-[#2B1F14]">
                    Copy-ready description
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={handleCopyClaim}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-md border border-[#C6B59C] bg-[#FDF9F2] px-3.5 py-2 text-xs font-semibold text-[#2B1F14] transition-colors hover:border-[#8D765B] hover:bg-[#EFE8DA]"
                >
                  {copied ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-[#3C6640]" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" />
                      Copy Text
                    </>
                  )}
                </button>
              </div>
              <pre className="mt-4 max-h-80 overflow-y-auto whitespace-pre-wrap break-words border border-[#D8CCBA] bg-[#F5EFE3] p-4 font-sans text-xs leading-relaxed text-[#3F3124]">
                {CLAIM_TEXT}
              </pre>
            </div>
          </div>
        </section>
      </main>

      {/* Clean Editorial Footer */}
      <footer className="border-t border-[#DDD2C1] bg-[#F5EFE3] py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-3 px-4 text-xs text-[#6B5642] sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <p>
            The High Agency Quest Map — Four-Seasons Growing-Tree Clay Edition · CC BY 4.0 ·{" "}
            <a
              href="https://poidh.xyz/base/bounty/1650"
              target="_blank"
              rel="noreferrer"
              className="underline decoration-[#C6B59C] underline-offset-4 hover:text-[#2B1F14]"
            >
              poidh bounty #1650
            </a>
          </p>
          <a
            href="./singapore_day1_final.mp4"
            download="singapore_day1_final.mp4"
            className="text-[11px] text-[#8B735B] underline decoration-[#D8CCBA] underline-offset-4 hover:text-[#2B1F14]"
          >
            Previous archive (#1640 MP4)
          </a>
        </div>
      </footer>

      {/* Full-Resolution Zoom & Inspection Modal */}
      {viewerOpen && (
        <div
          className="fixed inset-0 z-50 flex flex-col bg-[#1F1711]/95 text-[#FBF7F0]"
          role="dialog"
          aria-modal="true"
          aria-label="Full-resolution poster inspector"
        >
          <div className="flex items-center justify-between border-b border-white/15 px-4 py-3 sm:px-6">
            <span className="font-serif text-sm font-semibold sm:text-base">
              18 × 24 in Inspection View ({Math.round(zoom * 100)}%)
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(1, Number((z - 0.5).toFixed(1))))}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-white/20 text-[#FBF7F0] hover:bg-white/10"
                aria-label="Zoom out"
              >
                <ZoomOut className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(3, Number((z + 0.5).toFixed(1))))}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-white/20 text-[#FBF7F0] hover:bg-white/10"
                aria-label="Zoom in"
              >
                <ZoomIn className="h-4 w-4" />
              </button>
              <a
                href={active.png300Href}
                download={active.png300Name}
                className="hidden items-center gap-1.5 rounded-md bg-[#B84A2D] px-3 py-2 text-xs font-semibold text-white hover:bg-[#9D3B22] sm:inline-flex"
              >
                <ArrowDownToLine className="h-3.5 w-3.5" />
                5400×7200 PNG
              </a>
              <button
                type="button"
                onClick={() => setViewerOpen(false)}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-white/20 text-[#FBF7F0] hover:bg-white/10"
                aria-label="Close inspector"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-auto p-4 sm:p-8">
            <div
              className="mx-auto transition-[width] duration-200"
              style={{ width: `${Math.min(zoom, 3) * 100}%`, maxWidth: zoom === 1 ? "720px" : "none" }}
            >
              <img
                src={active.previewSrc}
                alt={active.previewAlt}
                className="block h-auto w-full shadow-2xl"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
