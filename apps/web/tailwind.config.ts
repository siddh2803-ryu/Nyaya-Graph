import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#14213D",
          700: "#2B3A5C",
        },
        brass: {
          600: "#A86B12",
        },
        surface: {
          0: "#FFFFFF",
          50: "#F5F6F8",
        },
        border: {
          200: "#DADDE3",
        },
        text: {
          900: "#1A1D23",
          600: "#555D6B",
        },
        verdict: {
          green: "#1E7F4F",
          amber: "#B7791F",
          amberBg: "#FFF6E0",
          red: "#B42318",
        },
        redacted: {
          grey: "#8A94A6",
        },
        diff: {
          removed: "#FDE2E1",
          added: "#DDF3E4",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "'Segoe UI'", "Roboto", "sans-serif"],
        serif: ["'Source Serif 4'", "Georgia", "Cambria", "'Times New Roman'", "Times", "serif"],
        mono: ["'JetBrains Mono'", "Menlo", "Monaco", "Consolas", "'Liberation Mono'", "monospace"],
      },
      borderRadius: {
        input: "8px",
        card: "12px",
      },
    },
  },
  plugins: [],
};

export default config;
