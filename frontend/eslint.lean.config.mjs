import react from 'eslint-plugin-react';

export default [{
  files: ['**/*.{js,jsx,mjs,cjs}'],
  plugins: { react },
  languageOptions: { ecmaVersion: 2022, sourceType: 'module', parserOptions: { ecmaFeatures: { jsx: true } } },
  linterOptions: { noInlineConfig: true, reportUnusedDisableDirectives: 'off' },
  rules: {
    complexity: ['error', 10],
    'max-depth': ['error', 3],
    'max-lines-per-function': ['error', { max: 50, skipBlankLines: true, skipComments: true }],
    'max-params': ['error', 4],
    'no-nested-ternary': 'error',
    'no-unused-vars': ['error', { varsIgnorePattern: '^React$' }],
    'react/jsx-uses-vars': 'error',
  },
}];
