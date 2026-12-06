#!/usr/bin/env bun
/**
 * profile-assets.ts
 *
 * Draws "Sheet 2 of 2" of the profile drawing set: a telemetry card built from live
 * GitHub data. The output is one self-contained SVG, with the lettering embedded as
 * outlines, so it looks the same on every machine.
 *
 *   bun scripts/profile-assets.ts                        # reads GH_LOGIN and GH_TOKEN from the environment
 *   bun scripts/profile-assets.ts --fixture data.json    # renders a saved snapshot, offline
 *   bun scripts/profile-assets.ts --out assets/telemetry.svg --login John-Ndichu
 *
 * Data sources, in order:
 *   1. GraphQL (needs a token): repos, languages by size, contribution calendar, commits, PRs.
 *   2. REST (public data only): repos and languages. No calendar, so the weekly chart is skipped.
 */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { medium, semibold } from "./barlow-glyphs.ts";
import type { Face } from "./barlow-glyphs.ts";

// ---------------------------------------------------------------- config
const argv = process.argv.slice(2);
const arg = (name: string): string | undefined => {
  const i = argv.indexOf(name);
  return i >= 0 ? argv[i + 1] : undefined;
};
const LOGIN = arg("--login") ?? process.env.GH_LOGIN ?? "John-Ndichu";
const TOKEN = process.env.GH_TOKEN ?? process.env.GITHUB_TOKEN ?? "";
const OUT = arg("--out") ?? "assets/telemetry.svg";
const FIXTURE = arg("--fixture");

const C = {
  ground: "#0b2c5f",
  ink: "#071d3d",
  plate: "#12417f",
  chalk: "#eaf2ff",
  draft: "#7fb2ff",
  red: "#ff5a4f",
};

// ---------------------------------------------------------------- data
interface Lang {
  name: string;
  size: number;
}
interface Day {
  date: string; // YYYY-MM-DD
  count: number;
}
interface Stats {
  login: string;
  repos: number;
  stars: number;
  followers: number;
  commits: number | null;
  prs: number | null;
  issues: number | null;
  total: number | null;
  langs: Lang[];
  days: Day[];
}

const QUERY = `
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}`;

interface GqlUser {
  followers: { totalCount: number };
  repositories: {
    totalCount: number;
    nodes: { stargazerCount: number; languages: { edges: { size: number; node: { name: string } }[] } }[];
  };
  contributionsCollection: {
    totalCommitContributions: number;
    totalPullRequestContributions: number;
    totalIssueContributions: number;
    contributionCalendar: {
      totalContributions: number;
      weeks: { contributionDays: { date: string; contributionCount: number }[] }[];
    };
  };
}

const rank = (m: Map<string, number>): Lang[] =>
  [...m].map(([name, size]) => ({ name, size })).sort((a, b) => b.size - a.size);

async function viaGraphql(): Promise<Stats> {
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { Authorization: `Bearer ${TOKEN}`, "Content-Type": "application/json", "User-Agent": "profile-assets" },
    body: JSON.stringify({ query: QUERY, variables: { login: LOGIN } }),
  });
  if (!res.ok) throw new Error(`GraphQL HTTP ${res.status}`);
  const json = (await res.json()) as { data?: { user: GqlUser | null }; errors?: { message: string }[] };
  if (json.errors?.length) throw new Error(json.errors.map((e) => e.message).join("; "));
  const u = json.data?.user;
  if (!u) throw new Error(`user ${LOGIN} not found`);

  const bytes = new Map<string, number>();
  let stars = 0;
  for (const r of u.repositories.nodes) {
    stars += r.stargazerCount;
    for (const e of r.languages.edges) bytes.set(e.node.name, (bytes.get(e.node.name) ?? 0) + e.size);
  }
  const cc = u.contributionsCollection;
  return {
    login: LOGIN,
    repos: u.repositories.totalCount,
    stars,
    followers: u.followers.totalCount,
    commits: cc.totalCommitContributions,
    prs: cc.totalPullRequestContributions,
    issues: cc.totalIssueContributions,
    total: cc.contributionCalendar.totalContributions,
    langs: rank(bytes),
    days: cc.contributionCalendar.weeks.flatMap((w) =>
      w.contributionDays.map((d) => ({ date: d.date, count: d.contributionCount })),
    ),
  };
}

async function viaRest(): Promise<Stats> {
  const headers: Record<string, string> = { Accept: "application/vnd.github+json", "User-Agent": "profile-assets" };
  if (TOKEN) headers.Authorization = `Bearer ${TOKEN}`;
  const get = async <T>(path: string): Promise<T> => {
    const res = await fetch(`https://api.github.com${path}`, { headers });
    if (!res.ok) throw new Error(`${path} -> HTTP ${res.status}`);
    return (await res.json()) as T;
  };
  const user = await get<{ followers: number }>(`/users/${LOGIN}`);
  const repos = await get<{ name: string; fork: boolean; stargazers_count: number }[]>(
    `/users/${LOGIN}/repos?per_page=100&type=owner`,
  );
  const own = repos.filter((r) => !r.fork);
  const bytes = new Map<string, number>();
  for (const r of own.slice(0, 40)) {
    const langs = await get<Record<string, number>>(`/repos/${LOGIN}/${r.name}/languages`);
    for (const [name, size] of Object.entries(langs)) bytes.set(name, (bytes.get(name) ?? 0) + size);
  }
  return {
    login: LOGIN,
    repos: own.length,
    stars: own.reduce((a, r) => a + r.stargazers_count, 0),
    followers: user.followers,
    commits: null,
    prs: null,
    issues: null,
    total: null,
    langs: rank(bytes),
    days: [],
  };
}

async function load(): Promise<Stats> {
  if (FIXTURE) return JSON.parse(readFileSync(FIXTURE, "utf8")) as Stats;
  if (TOKEN) {
    try {
      return await viaGraphql();
    } catch (err) {
      console.warn(`GraphQL failed (${(err as Error).message}); falling back to REST`);
    }
  }
  return viaRest();
}

// ---------------------------------------------------------------- lettering
type Weight = "medium" | "semibold";
const FACES: Record<Weight, Face> = { medium, semibold };
const used = new Map<string, string>(); // glyph id -> path data

const r1 = (v: number): string => String(Math.round(v * 10) / 10);
const glyph = (w: Weight, ch: string): [number, string] | undefined => FACES[w].glyphs[ch] ?? FACES[w].glyphs["?"];

function measure(s: string, size: number, w: Weight = "medium", tracking = 0): number {
  const k = size / FACES[w].upm;
  let sum = 0;
  let count = 0;
  for (const ch of s) {
    sum += (glyph(w, ch)?.[0] ?? 0) * k;
    count++;
  }
  return sum + tracking * Math.max(0, count - 1);
}

interface TextOpts {
  weight?: Weight;
  tracking?: number;
  anchor?: "start" | "middle" | "end";
  opacity?: number;
}

function text(s: string, x: number, y: number, size: number, fill: string, o: TextOpts = {}): string {
  const w = o.weight ?? "medium";
  const k = size / FACES[w].upm;
  const tr = o.tracking ?? 0;
  const total = measure(s, size, w, tr);
  const ax = o.anchor === "middle" ? -total / 2 : o.anchor === "end" ? -total : 0;
  let cx = 0;
  let uses = "";
  for (const ch of s) {
    const g = glyph(w, ch);
    if (g && ch !== " ") {
      const id = `${w === "medium" ? "m" : "s"}${ch.codePointAt(0)}`;
      if (!used.has(id)) used.set(id, g[1]);
      uses += `<use xlink:href="#${id}" x="${r1(cx)}"/>`;
    }
    cx += (g?.[0] ?? 0) + tr / k;
  }
  const op = o.opacity !== undefined ? ` fill-opacity="${o.opacity}"` : "";
  return `<g transform="translate(${r1(x + ax)} ${r1(y)}) scale(${k.toFixed(5)} ${(-k).toFixed(5)})" fill="${fill}"${op}>${uses}</g>`;
}

const esc = (s: string): string => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const fmt = (n: number): string => n.toLocaleString("en-US");

// ---------------------------------------------------------------- derived numbers
function weekly(days: Day[]): { total: number; first: string }[] {
  const out: { total: number; first: string }[] = [];
  for (const d of days) {
    const dow = new Date(`${d.date}T00:00:00Z`).getUTCDay();
    if (out.length === 0 || dow === 0) out.push({ total: 0, first: d.date });
    out[out.length - 1].total += d.count;
  }
  return out;
}

function longestStreak(days: Day[]): number {
  let best = 0;
  let run = 0;
  for (const d of days) {
    run = d.count > 0 ? run + 1 : 0;
    if (run > best) best = run;
  }
  return best;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// ---------------------------------------------------------------- drawing
interface Seg {
  name: string;
  pct: number;
  paint: string;
}

function render(s: Stats, updated: string): string {
  const W = 1000;
  const hasCal = s.days.length > 0;

  // figures for the left column
  const active = s.days.filter((d) => d.count > 0).length;
  const busiest = s.days.reduce((a, d) => Math.max(a, d.count), 0);
  const rows: [string, string][] = [["Public repositories", fmt(s.repos)]];
  if (s.total !== null) rows.push(["Contributions, last 12 months", fmt(s.total)]);
  if (s.commits !== null) rows.push(["Commits", fmt(s.commits)]);
  if (s.prs !== null) rows.push(["Pull requests", fmt(s.prs)]);
  if (hasCal) {
    rows.push(["Active days", fmt(active)]);
    rows.push(["Busiest day", fmt(busiest)]);
    rows.push(["Longest streak, days", fmt(longestStreak(s.days))]);
  }
  if (s.langs.length) rows.push(["Languages used", fmt(s.langs.length)]);
  if (s.stars > 0) rows.push(["Stars earned", fmt(s.stars)]);
  const shown = rows.slice(0, 9);

  // language segments, each drawn with its own material hatch
  const total = s.langs.reduce((a, l) => a + l.size, 0);
  const segs: Seg[] = [];
  if (total > 0) {
    const major = s.langs.filter((l) => l.size / total >= 0.01).slice(0, 6);
    const rest = total - major.reduce((a, l) => a + l.size, 0);
    major.forEach((l, i) => segs.push({ name: l.name, pct: (l.size / total) * 100, paint: `fill="url(#h${i})"` }));
    if (rest / total >= 0.005) {
      segs.push({ name: "Other", pct: (rest / total) * 100, paint: `fill="${C.draft}" fill-opacity="0.45"` });
    }
  }

  // layout: everything under the heading is measured from the content above it
  const contentBottom = Math.max(190 + (shown.length - 1) * 28 + 9, segs.length ? 246 + (segs.length - 1) * 26 + 6 : 216);
  const chartHead = contentBottom + 52;
  const top = chartHead + 38;
  const bottom = top + 104;
  const tbY = hasCal ? bottom + 50 : contentBottom + 44;
  const H = tbY + 68;

  const body: string[] = [];

  // frame and zone marks, same vocabulary as sheet 1
  body.push(
    `<rect x="10" y="10" width="980" height="${H - 20}" fill="none" stroke="${C.chalk}" stroke-opacity="0.45"/>`,
    `<rect x="20" y="20" width="960" height="${H - 40}" fill="none" stroke="${C.chalk}" stroke-width="1.6"/>`,
  );
  for (let i = 1; i < 8; i++) {
    const x = 20 + 120 * i;
    body.push(`<path d="M${x} 10V20M${x} ${H - 20}V${H - 10}" stroke="${C.chalk}" stroke-opacity="0.45"/>`);
  }
  for (let i = 0; i < 8; i++) {
    const x = 20 + 120 * i + 60;
    body.push(text(String(i + 1), x, 17.3, 8, C.chalk, { anchor: "middle", opacity: 0.6 }));
    body.push(text(String(i + 1), x, H - 12.4, 8, C.chalk, { anchor: "middle", opacity: 0.6 }));
  }
  const zoneRows = Math.max(2, Math.round((H - 40) / 125));
  const rowH = (H - 40) / zoneRows;
  for (let i = 0; i < zoneRows; i++) {
    const y = 20 + rowH * i;
    if (i > 0) body.push(`<path d="M10 ${r1(y)}H20M980 ${r1(y)}H990" stroke="${C.chalk}" stroke-opacity="0.45"/>`);
    const ch = String.fromCharCode(65 + i);
    body.push(text(ch, 15, y + rowH / 2 + 3, 8, C.chalk, { anchor: "middle", opacity: 0.6 }));
    body.push(text(ch, 985, y + rowH / 2 + 3, 8, C.chalk, { anchor: "middle", opacity: 0.6 }));
  }

  // heading
  body.push(text("Telemetry", 56, 84, 44, C.chalk, { weight: "semibold" }));
  body.push(text(`Live from the GitHub API for ${s.login}`, 56, 112, 17, C.draft));

  // left column: schedule of figures
  body.push(text("Schedule", 56, 152, 14, C.draft, { tracking: 0.3 }));
  body.push(`<path d="M56 160H456" stroke="${C.draft}" stroke-opacity="0.5"/>`);
  shown.forEach(([label, value], i) => {
    const y = 190 + i * 28;
    body.push(text(label, 56, y, 17, C.chalk, { opacity: 0.92 }));
    body.push(text(value, 456, y, 19, C.chalk, { weight: "semibold", anchor: "end" }));
    body.push(`<path d="M56 ${y + 9}H456" stroke="${C.chalk}" stroke-opacity="0.16"/>`);
  });

  // right column: languages by size
  body.push(text("Languages by size", 520, 152, 14, C.draft, { tracking: 0.3 }));
  body.push(`<path d="M520 160H944" stroke="${C.draft}" stroke-opacity="0.5"/>`);
  if (segs.length) {
    let x = 520;
    segs.forEach((g, i) => {
      const w = (g.pct / 100) * 424;
      body.push(`<rect x="${r1(x)}" y="174" width="${r1(w)}" height="28" ${g.paint} stroke="${C.chalk}" stroke-width="1.3"/>`);
      const y = 246 + i * 26;
      body.push(`<rect x="520" y="${y - 14}" width="28" height="16" ${g.paint} stroke="${C.chalk}" stroke-width="1.2"/>`);
      body.push(text(g.name, 562, y, 17, C.chalk));
      body.push(text(`${g.pct.toFixed(1)}%`, 944, y, 17, C.chalk, { weight: "semibold", anchor: "end" }));
      x += w;
    });
  } else {
    body.push(text("No language data yet", 520, 192, 17, C.draft));
  }

  // bottom: contributions per week, plotted as an instrument trace
  if (hasCal) {
    const wk = weekly(s.days);
    const px0 = 96;
    const px1 = 944;
    const max = Math.max(4, ...wk.map((w) => w.total));
    const xAt = (i: number): number => px0 + (wk.length > 1 ? (i * (px1 - px0)) / (wk.length - 1) : 0);
    const yAt = (v: number): number => bottom - (v / max) * (bottom - top);

    body.push(text("Contributions per week, last 12 months", 56, chartHead, 14, C.draft, { tracking: 0.3 }));
    body.push(`<path d="M56 ${chartHead + 8}H944" stroke="${C.draft}" stroke-opacity="0.5"/>`);
    for (const f of [0, 0.5, 1]) {
      const y = bottom - f * (bottom - top);
      const dash = f === 0 ? "" : ' stroke-dasharray="3 4"';
      body.push(`<path d="M${px0} ${r1(y)}H${px1}" stroke="${C.draft}" stroke-opacity="${f === 0 ? 0.7 : 0.22}"${dash}/>`);
      body.push(text(String(Math.round(max * f)), px0 - 10, y + 4, 11, C.draft, { anchor: "end" }));
    }
    const line = wk.map((w, i) => `${i === 0 ? "M" : "L"}${r1(xAt(i))} ${r1(yAt(w.total))}`).join(" ");
    body.push(`<path d="${line} L${r1(xAt(wk.length - 1))} ${bottom} L${px0} ${bottom} Z" fill="url(#hArea)"/>`);
    body.push(`<path d="${line}" fill="none" stroke="${C.chalk}" stroke-width="1.8" stroke-linejoin="round"/>`);

    // peak callout
    let peak = 0;
    wk.forEach((w, i) => {
      if (w.total > wk[peak].total) peak = i;
    });
    if (wk[peak].total > 0) {
      const x = xAt(peak);
      const y = yAt(wk[peak].total);
      const lx = Math.min(Math.max(x, px0 + 56), px1 - 56);
      body.push(`<circle cx="${r1(x)}" cy="${r1(y)}" r="3.6" fill="${C.red}"/>`);
      body.push(text(`Peak week: ${fmt(wk[peak].total)}`, lx, y - 9, 13, C.chalk, { weight: "semibold", anchor: "middle" }));
    }

    // month ticks (a partial first month is left unlabelled)
    const monthOf = (i: number): number => Number(wk[i].first.slice(5, 7)) - 1;
    let prev = -1;
    let lastX = -100;
    wk.forEach((_, i) => {
      const m = monthOf(i);
      if (m === prev) return;
      prev = m;
      if (i === 0 && wk.length > 1 && monthOf(1) !== m) return;
      const x = xAt(i);
      if (x - lastX >= 34 && x < px1 - 18) {
        body.push(`<path d="M${r1(x)} ${bottom}v5" stroke="${C.draft}" stroke-opacity="0.7"/>`);
        body.push(text(MONTHS[m], x, bottom + 20, 12, C.draft, { anchor: "middle" }));
        lastX = x;
      }
    });
  }

  // title block + provenance
  body.push(text("Generated by scripts/profile-assets.ts", 56, tbY + 26, 13, C.draft));
  body.push(`<rect x="690" y="${tbY}" width="290" height="38" fill="${C.ink}" fill-opacity="0.55" stroke="${C.chalk}" stroke-width="1.4"/>`);
  const cells: [string, string][] = [["Source", "api.github.com"], ["Updated", updated], ["Sheet", "2 of 2"]];
  cells.forEach(([lab, val], i) => {
    const x = 690 + (290 / 3) * i;
    if (i) body.push(`<path d="M${r1(x)} ${tbY}v38" stroke="${C.chalk}" stroke-opacity="0.7"/>`);
    body.push(text(lab, x + 8, tbY + 13, 10.5, C.draft, { tracking: 0.3 }));
    body.push(text(val, x + 8, tbY + 30, val.length > 12 ? 12.5 : 15, C.chalk, { weight: "semibold" }));
  });

  // defs are built last because text() registers the glyphs it uses
  const hatch = (id: string, inner: string): string =>
    `<pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="${C.ink}" fill-opacity="0.55"/>${inner}</pattern>`;
  const diagA = `M0 6L6 0M-1.5 1.5L1.5-1.5M4.5 7.5L7.5 4.5`;
  const diagB = `M0 0L6 6M-1.5 4.5L1.5 7.5M4.5-1.5L7.5 1.5`;
  const ln = (d: string): string => `<path d="${d}" stroke="${C.chalk}" stroke-width="1.1" fill="none"/>`;
  const defs = [
    `<radialGradient id="bg" cx="0.5" cy="0.35" r="0.9"><stop offset="0" stop-color="#15498f"/><stop offset="1" stop-color="${C.ground}"/></radialGradient>`,
    `<pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M20 0V100M40 0V100M60 0V100M80 0V100M0 20H100M0 40H100M0 60H100M0 80H100" stroke="#9cc3ff" stroke-opacity="0.05" fill="none"/><path d="M0 0H100M0 0V100" stroke="#9cc3ff" stroke-opacity="0.11" fill="none"/></pattern>`,
    `<clipPath id="sheet"><rect width="${W}" height="${H}" rx="14"/></clipPath>`,
    hatch("h0", `<rect width="6" height="6" fill="${C.chalk}" fill-opacity="0.92"/>`),
    hatch("h1", ln(diagA)),
    hatch("h2", ln(diagB)),
    hatch("h3", ln(diagA) + ln(diagB)),
    hatch("h4", `<circle cx="3" cy="3" r="1.15" fill="${C.chalk}"/>`),
    hatch("h5", ln("M0 1.5H6M0 4.5H6")),
    `<pattern id="hArea" width="6" height="6" patternUnits="userSpaceOnUse"><path d="${diagA}" stroke="${C.draft}" stroke-opacity="0.42" stroke-width="1" fill="none"/></pattern>`,
    ...[...used].map(([id, d]) => `<path id="${id}" d="${d}"/>`),
  ].join("");

  const topLangs = s.langs.slice(0, 3).map((l) => l.name).join(", ");
  const desc =
    `${s.repos} public repositories` +
    (s.total !== null ? `, ${s.total} contributions in the last 12 months` : "") +
    (topLangs ? `. Top languages: ${topLangs}.` : ".") +
    ` Updated ${updated}.`;

  return `<?xml version="1.0" encoding="UTF-8"?>
<!-- Lettering: Barlow Semi Condensed, (c) The Barlow Project Authors, SIL Open Font License 1.1 -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="t d">
<title id="t">Telemetry for ${esc(s.login)}</title>
<desc id="d">${esc(desc)}</desc>
<defs>${defs}</defs>
<g clip-path="url(#sheet)">
<rect width="${W}" height="${H}" fill="url(#bg)"/>
<rect width="${W}" height="${H}" fill="url(#grid)"/>
${body.join("\n")}
</g>
</svg>
`;
}

// ---------------------------------------------------------------- main
const stats = await load();
const svg = render(stats, new Date().toISOString().slice(0, 10));
mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(OUT, svg);
console.log(`wrote ${OUT} (${(svg.length / 1024).toFixed(1)} KB): ${stats.repos} repos, ${stats.langs.length} languages, ${stats.days.length} days`);
