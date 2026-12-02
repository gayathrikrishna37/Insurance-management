import { useContext } from "react";
import { ThemeContext } from "../context/ThemeContext.jsx";

// const { theme, toggleTheme } = useTheme();
export default function useTheme() {
  return useContext(ThemeContext);
}
