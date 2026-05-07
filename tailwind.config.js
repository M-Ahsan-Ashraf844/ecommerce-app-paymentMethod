/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./payapp/templates/**/*.html", // templates are inside payapp
    "./payapp/static/js/**/*.js",
    "./payapp/static/src/**/*.{js,jsx,ts,tsx,html}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
};
