import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        navy: "#07111F",
        panel: "#0E1C30",
        panelBorder: "#1E3554",
      },
    },
  },
  plugins: [],
};
export default config;
