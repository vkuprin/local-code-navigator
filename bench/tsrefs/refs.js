// Usage: refs <refs|impls> <file relative to /app> <Name or Class.member>
// Prints one line per reference: <file>:<line> <def|ref> <text of that line, trimmed>
// Uses the corpus tsconfig.json, so path aliases (@server/*, ~/*) resolve.
const ts = require("typescript");
const fs = require("fs");
const path = require("path");

const root = "/app";
const [cmd, rel, name] = process.argv.slice(2);
const cfgPath = ts.findConfigFile(root, ts.sys.fileExists, "tsconfig.json");
const cfg = ts.readConfigFile(cfgPath, ts.sys.readFile);
const parsed = ts.parseJsonConfigFileContent(cfg.config, ts.sys, root);
const files = parsed.fileNames;
const host = {
  getScriptFileNames: () => files,
  getScriptVersion: () => "1",
  getScriptSnapshot: (f) => (fs.existsSync(f) ? ts.ScriptSnapshot.fromString(fs.readFileSync(f, "utf8")) : undefined),
  getCurrentDirectory: () => root,
  getCompilationSettings: () => parsed.options,
  getDefaultLibFileName: (o) => ts.getDefaultLibFilePath(o),
  fileExists: ts.sys.fileExists, readFile: ts.sys.readFile, readDirectory: ts.sys.readDirectory,
  directoryExists: ts.sys.directoryExists, getDirectories: ts.sys.getDirectories,
};
const ls = ts.createLanguageService(host, ts.createDocumentRegistry());
const file = path.join(root, rel);
const sf = ls.getProgram().getSourceFile(file);
if (!sf) { console.error("not in program: " + rel); process.exit(2); }

const [outer, inner] = name.includes(".") ? name.split(".") : [null, name];
let target = null;
function nameOf(n) { return n.name && ts.isIdentifier(n.name) ? n.name.text : null; }
function visit(n, inClass) {
  if (target) return;
  const isClassLike = ts.isClassDeclaration(n) || ts.isInterfaceDeclaration(n) || ts.isObjectLiteralExpression(n);
  if (isClassLike) {
    const cname = nameOf(n);
    if (!outer && cname === inner) { target = n.name; return; }
    if (outer && cname === outer) { n.forEachChild((m) => { if (!target && nameOf(m) === inner) target = m.name; }); return; }
  }
  if (!outer && (ts.isFunctionDeclaration(n) || ts.isVariableDeclaration(n) || ts.isTypeAliasDeclaration(n) || ts.isEnumDeclaration(n)) && nameOf(n) === inner) { target = n.name; return; }
  n.forEachChild((c) => visit(c, inClass));
}
visit(sf);
if (!target) { console.error("declaration not found: " + name + " in " + rel); process.exit(2); }
const pos = target.getStart(sf);
const lines = (f) => fs.readFileSync(f, "utf8").split("\n");
const cache = {};
function show(f, start, kind) {
  const s = ls.getProgram().getSourceFile(f);
  const { line } = s.getLineAndCharacterOfPosition(start);
  cache[f] = cache[f] || lines(f);
  console.log(`${path.relative(root, f)}:${line + 1} ${kind} ${cache[f][line].trim().slice(0, 160)}`);
}
if (cmd === "refs") {
  for (const group of ls.findReferences(file, pos) || [])
    for (const r of group.references) show(r.fileName, r.textSpan.start, r.isDefinition ? "def" : "ref");
} else if (cmd === "impls") {
  for (const r of ls.getImplementationAtPosition(file, pos) || []) show(r.fileName, r.textSpan.start, "impl");
} else { console.error("cmd must be refs or impls"); process.exit(2); }
