import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const root = process.argv[2];
if (!root) throw new Error('Supply a Nabsun source checkout.');

function update(relative, changes) {
  const path = join(root, relative);
  let source = readFileSync(path, 'utf8').replaceAll('\r\n', '\n');
  for (const [before, after] of changes) {
    if (source.split(before).length !== 2) {
      throw new Error(`Nabsun source changed: ${relative} must contain exactly one match for ${before}`);
    }
    source = source.replace(before, after);
  }
  writeFileSync(path, source);
}

update('src/main/store.ts', [
  ["provider: 'local',", "provider: 'ollama',"],
  ["ollama: 'llama3.1',", "ollama: 'qwen3.5',"],
]);

update('src/main/index.ts', [
  ["  app.on('second-instance', () => {", `  const openWebLinks = (args: string[]) => {
    for (const arg of args) {
      let url: URL;
      try { url = new URL(arg); } catch { continue; }
      if (url.protocol === 'http:' || url.protocol === 'https:') {
        win.tabs.create(url.href);
      }
    }
  };
  openWebLinks(process.argv.slice(1));
  app.on('second-instance', (_event, args) => {`],
  ["    win.window.focus();\n  });\n\n  app.on('before-quit'", "    win.window.focus();\n    openWebLinks(args.slice(1));\n  });\n\n  app.on('before-quit'"],
]);
