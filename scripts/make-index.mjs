#!/usr/bin/env node
/**
 * 从当前 git 提交生成 DSH 插件市场索引（format 1）。
 *
 * 用法：
 *   node scripts/make-index.mjs --repo https://github.com/yuyaxiong/dsh-vercel
 *
 * 可选：
 *   --version 0.1.0     包版本（默认取 package.json 的 version）
 *   --commit <sha>      安装钉住的提交（默认取当前 HEAD）
 *   --out market/index.json
 *   --timestamp <秒>    publishTimestamp（默认取当前提交时间）
 *
 * 索引里每个版本都钉死 commit：git 来源不允许分支或 tag，必须是 40 位 SHA。
 */
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from "node:fs";
import { dirname } from "node:path";

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] !== undefined ? args[index + 1] : fallback;
};

const pkg = JSON.parse(readFileSync("package.json", "utf8"));
const repo = opt("--repo", "");
if (!/^https:\/\/[^/]+\/[^/]+\/[^/]+$/u.test(repo)) {
  console.error("需要 --repo https://github.com/<owner>/<repo>（https、至少两段路径、不要 .git 后缀）");
  process.exit(1);
}

const git = (...argv) => execFileSync("git", argv, { encoding: "utf8" }).trim();
const commit = opt("--commit", git("rev-parse", "HEAD"));
if (!/^[0-9a-f]{40}$/u.test(commit)) {
  console.error(`commit 必须是完整 40 位小写 SHA，当前是 ${commit}`);
  process.exit(1);
}
const timestamp = Number(opt("--timestamp", git("show", "-s", "--format=%ct", commit) || Math.floor(Date.now() / 1000)));
const version = opt("--version", pkg.version);
const out = opt("--out", "market/index.json");

const doc = {
  format: 1,
  title: { en: pkg.name, zh: "DSH 的 Vercel 连接" },
  description: {
    en: pkg.description,
    zh: "把 DeepSeek Harness 接到 Vercel 官方 MCP 服务器：装上 @deepseek-ai/dsh-mcp-client，直连 https://mcp.vercel.com，令牌从环境变量读取，不进包。",
  },
  metadata: {
    categories: { deployment: { title: { en: "Deployment", zh: "部署" } } },
    labels: {
      bundle: { title: { en: "Bundle", zh: "组合包" } },
      "local-only": { title: { en: "Local only", zh: "纯本地" } },
    },
    sortKeys: { downloads: { title: { en: "Downloads", zh: "下载量" }, order: "desc" } },
  },
  plugins: [
    {
      name: pkg.name,
      title: { en: "Vercel", zh: "Vercel" },
      description: {
        en: "Connects DSH to the official Vercel MCP server at https://mcp.vercel.com. The model gains the Vercel tools as mcp__vercel__*: projects, deployments, runtime logs, analytics, domains, AI Gateway.",
        zh: "把 DSH 接到 Vercel 官方 MCP 服务器 https://mcp.vercel.com。模型获得 mcp__vercel__* 工具：项目、部署、运行日志、分析、域名、AI Gateway。",
      },
      icon: "icon.svg",
      author: pkg.author,
      homepage: repo,
      repository: { url: repo },
      metadata: {
        category: "deployment",
        keywords: ["vercel", "mcp", "deploy", "deployment", "logs", "analytics", "部署", "日志"],
        labels: ["bundle", "local-only"],
        sortKeys: { downloads: 0 },
      },
      versions: [
        {
          version,
          publishTimestamp: timestamp,
          source: { type: "git", url: repo, commit },
          engines: pkg.engines ?? {},
        },
      ],
    },
  ],
};

mkdirSync(dirname(out), { recursive: true });
// 图标和索引同目录：相对 icon 才能在 Pages / jsDelivr 下都解析得到
try { copyFileSync("icon.svg", `${dirname(out)}/icon.svg`); } catch {}
writeFileSync(out, `${JSON.stringify(doc, null, 2)}\n`);
console.log(`写入 ${out}`);
console.log(`  ${pkg.name}@${version} → git ${repo}@${commit.slice(0, 12)}… · engines=${JSON.stringify(doc.plugins[0].versions[0].engines)}`);
