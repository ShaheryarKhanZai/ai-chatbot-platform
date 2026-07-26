import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        base: {
          950: "#0A0C10",
          900: "#12151B",
          800: "#1A1E27",
          700: "#242938",
          600: "#333A4D",
        },
        ink: {
          100: "#F4F6FB",
          300: "#B9C0D1",
          500: "#7C86A1",
        },
        signal: {
          DEFAULT: "#F2A93B",
          dim: "#8A6A2E",
        },
        wire: {
          DEFAULT: "#5B8CFF",
          dim: "#2E4A99",
        },
      },
      fontFamily: {
        // Distinct per-role stacks instead of one default -- display leans
        // on the tighter geometric system faces (SF Pro Display / Segoe UI),
        // body favors the humanist reading faces, mono pulls the coding
        // faces most developers already have installed.
        display: [
          "-apple-system", "SF Pro Display", "Segoe UI", "Inter", "system-ui", "sans-serif",
        ],
        body: [
          "Inter", "-apple-system", "Segoe UI", "Roboto", "Helvetica Neue", "system-ui", "sans-serif",
        ],
        mono: [
          "SF Mono", "Menlo", "Consolas", "Roboto Mono", "ui-monospace", "monospace",
        ],
      },
      borderRadius: {
        sm: "4px",
        md: "8px",
        lg: "12px",
      },
      keyframes: {
        pulseDot: {
          "0%, 100%": { opacity: "0.3" },
          "50%": { opacity: "1" },
        },
      },
      animation: {
        pulseDot: "pulseDot 1.2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
export default config;
