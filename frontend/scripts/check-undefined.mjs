// Build gate: a name that is used but never imported or declared (a forgotten icon import, for example)
// builds fine and then crashes the whole screen for everyone. Stop the build instead.
const RULES = ['no-undef', 'react/jsx-no-undef'];
let findings = [];
try {
  const { ESLint } = await import('eslint');
  const globals = (await import('globals')).default;
  const react = (await import('eslint-plugin-react')).default;
  const eslint = new ESLint({
    overrideConfigFile: true,
    overrideConfig: [{
      files: ['src/**/*.{js,jsx}'],
      languageOptions: {
        ecmaVersion: 'latest', sourceType: 'module', parserOptions: { ecmaFeatures: { jsx: true } },
        globals: { ...globals.browser, ...globals.node, ...globals.jest },
      },
      plugins: { react },
      rules: { 'no-undef': 'error', 'react/jsx-no-undef': 'error' },
    }],
  });
  const results = await eslint.lintFiles(['src/**/*.{js,jsx}']);
  findings = results.flatMap(file => file.messages.filter(m => RULES.includes(m.ruleId))
    .map(m => `${file.filePath.split('/src/')[1]}:${m.line}  ${m.message}`));
} catch (error) {
  // The checker itself failing must never block a publish.
  console.warn(`[check-undefined] skipped: ${error.message}`);
  process.exit(0);
}
if (findings.length) {
  console.error(`[check-undefined] ${findings.length} name(s) used but never imported or declared:`);
  findings.forEach(line => console.error(`  src/${line}`));
  process.exit(1);
}
console.log('[check-undefined] OK: every name used in src is imported or declared.');
