import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { keycloakify } from "keycloakify/vite-plugin";
import { defineConfig } from "vite";

// https://vitejs.dev/config/
export default defineConfig({
    plugins: [
        react(),
        tailwindcss(),
        keycloakify({
            themeName: "lexworkspace",
            accountThemeImplementation: "none",
            // We run Keycloak 26 only, so build exactly one JAR.
            keycloakVersionTargets: {
                "22-to-25": false,
                "all-other-versions": "lexworkspace-keycloak-theme.jar"
            }
        })
    ],
    // Fixed port: 5173 is another local project and 5174 is the LexWorkspace app.
    server: { port: 5175, strictPort: true },
    resolve: {
        alias: { "@": path.resolve(import.meta.dirname, "./src") }
    }
});
