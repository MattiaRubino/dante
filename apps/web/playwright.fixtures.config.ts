import { defineConfig } from '@playwright/test';
import panel from './playwright.session-panel.config';

export default defineConfig(panel, {
  testDir: './tests-browser',
  preserveOutput: 'always',
});
