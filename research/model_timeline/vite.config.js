import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [{
            debugName: "Benchmark reports by folder",
            name(id) {
              return id.match(/\/benchmark_results\/([^/]+)\/.*\.md\?raw$/)?.[1];
            },
          }],
        },
      },
    },
  },
});
