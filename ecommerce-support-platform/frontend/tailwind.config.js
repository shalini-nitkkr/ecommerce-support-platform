/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: "#101a22", 900: "#16212b", 800: "#1f2d39", 700: "#2c3d4c", 500: "#5c6f7e", 300: "#9eadb8" },
        paper: { DEFAULT: "#f5f6f4", card: "#ffffff", line: "#dde1dc" },
        brand: { 50: "#e7f4f2", 100: "#c8e6e2", 500: "#12908a", 600: "#0e7c73", 700: "#0a6159" },
        saffron: { 50: "#fff4e0", 600: "#b86e00", 700: "#8f5500" },
      },
      fontFamily: {
        sans: ['"Source Sans 3"', "ui-sans-serif", "system-ui", "-apple-system", '"Segoe UI"', "Roboto", "sans-serif"],
      },
    },
  },
  plugins: [],
};
