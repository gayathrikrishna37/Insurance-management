import { useContext } from "react";
import { AuthContext } from "../context/AuthContext.jsx";

// Gives any component access to { user, login, logout, updateUser }
export default function useAuth() {
  return useContext(AuthContext);
}
