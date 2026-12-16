const { defineConfig } = require('@playwright/test');

const PORT = 8081;

module.exports = defineConfig({
  testDir: './e2e',
  workers: 1,
  timeout: 30000,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
    ['junit', { outputFile: 'test-results/junit.xml' }],
  ],
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `java -jar ../todo-app/target/todo-app-0.0.1-SNAPSHOT.jar --server.port=${PORT} --spring.datasource.url=jdbc:h2:mem:e2e;DB_CLOSE_DELAY=-1`,
    url: `http://localhost:${PORT}/actuator/health`,
    reuseExistingServer: false,
    timeout: 120000,
  },
});
