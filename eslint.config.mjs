import js from '@eslint/js';
import { defineConfig } from 'eslint/config';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default defineConfig(
  {
    ignores: [
      '**/node_modules/**',
      '**/.turbo/**',
      '**/coverage/**',
      '**/dist/**',
      '**/build/**',
      '**/.expo/**',
      '**/routeTree.gen.ts',
      'packages/api-client/src/generated/**',
      'docs/**',
      'temp/**',
      'prototypes/**',
      'assets/brand/mascot/3d/prova-web/**',
      'apps/backend/**',
      'infra/**',
      'tests/system/**',
    ],
  },
  {
    files: ['**/*.{js,mjs,cjs}'],
    extends: [js.configs.recommended],
  },
  {
    files: ['**/*.{ts,tsx}'],
    extends: [js.configs.recommended, tseslint.configs.recommendedTypeChecked],
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
  },
  {
    files: ['apps/web/src/**/*.{ts,tsx}'],
    extends: [reactHooks.configs.flat.recommended],
  },
);
