/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          50:  "#e8eef7",
          100: "#c5d3eb",
          500: "#3a6bc4",
          600: "#2d5aad",
          700: "#1a3c6e",
          800: "#122a52",
          900: "#0a1a38",
        },
        accent: {
          400: "#f0b84a",
          500: "#e8a020",
          600: "#c07818",
        },
        geo: {
          green:  "#2e7d32",
          red:    "#c62828",
          yellow: "#f9a825",
          blue:   "#1565c0",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
