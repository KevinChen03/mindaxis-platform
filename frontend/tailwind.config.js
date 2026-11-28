/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#191815",
        paper: "#f7f4ec",
        muted: "#6f6a60",
        line: "#ded8ca",
        copper: "#b86f3c",
        moss: "#586a55",
        blue: "#3f6f87",
        black: "#000000",
      },
      boxShadow: {
        soft: "0 18px 60px rgba(25, 24, 21, 0.10)",
        lift: "0 20px 80px rgba(25, 24, 21, 0.16)"
      }
    }
  },
  plugins: []
};
