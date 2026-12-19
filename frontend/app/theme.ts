"use client";
import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#1f4e79" },
    secondary: { main: "#b4462b" },
    background: { default: "#f4f6f9" },
  },
  shape: { borderRadius: 8 },
  typography: { fontFamily: "Inter, Segoe UI, Roboto, Helvetica, Arial, sans-serif" },
});
