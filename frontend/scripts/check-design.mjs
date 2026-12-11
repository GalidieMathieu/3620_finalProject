import { readFileSync, readdirSync } from 'node:fs';
import { resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const src = resolve(root, 'src');
const tokenFile = resolve(src, 'styles/tokens.css');
const tokenText = readFileSync(tokenFile, 'utf8');
const tokens = new Set([...tokenText.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((match) => match[1]));
const catalog = readFileSync(
  resolve(root, '../docs/architecture/frontend/design-system/COMPONENT_CATALOG.md'),
  'utf8',
);
const errors = [];
const classes = new Map();

function walk(directory) {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = resolve(directory, entry.name);
    return entry.isDirectory() ? walk(path) : [path];
  });
}

for (const path of walk(src).filter((path) => /\.(css|tsx?|jsx?)$/.test(path))) {
  const text = readFileSync(path, 'utf8');
  const name = relative(root, path);
  if (
    path !== tokenFile &&
    /#[\da-f]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|hwb|lab|lch|color)\(/i.test(text)
  ) {
    errors.push(`${name}: literal color outside canonical tokens`);
  }
  for (const match of text.matchAll(/var\((--[a-z0-9-]+)\s*[,)]/g)) {
    if (!tokens.has(match[1])) errors.push(`${name}: undefined token ${match[1]}`);
  }
  if (path.startsWith(resolve(src, 'components'))) {
    for (const match of text.matchAll(/export\s+(?:function|const)\s+([A-Z]\w*)/g)) {
      if (!catalog.includes(`| ${match[1]} |`))
        errors.push(`${name}: undocumented shared component ${match[1]}`);
    }
  }
  for (const match of text.matchAll(/className="([^"]+)"/g)) {
    const value = match[1];
    const parts = value.split(/\s+/);
    if (
      parts[0] === 'button' &&
      parts
        .slice(1)
        .some(
          (part) =>
            ![
              'primary',
              'secondary',
              'subtle',
              'small',
              'danger',
              'danger-text',
              'mobile-help',
            ].includes(part),
        )
    ) {
      errors.push(`${name}: undocumented button variant ${value}`);
    }
    if (parts.length >= 5) classes.set(value, (classes.get(value) ?? 0) + 1);
  }
}
for (const [value, count] of classes) {
  if (count >= 3) console.log(`REVIEW: repeated styling (${count} uses): ${value}`);
}
for (const error of errors) console.error(`FAIL: ${error}`);
if (errors.length) process.exitCode = 1;
else
  console.log('PASS: color/token/shared-component/variant guards; visual review remains required.');
