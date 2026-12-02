import { createContext, useState } from "react";
import * as userService from "../services/userService";

export const AuthContext = createContext(null);

function loadStoredUser() {
  try {
    return JSON.parse(localStorage.getItem("user"));
  } catch {
    return null;
  }
}

// Keeps the logged-in user available to the whole app
export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadStoredUser);

  const login = async (email, password) => {
    const { access_token, user: loggedIn } = await userService.login(email, password);
    localStorage.setItem("token", access_token);
    localStorage.setItem("user", JSON.stringify(loggedIn));
    setUser(loggedIn);
    return loggedIn;
  };

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    setUser(null);
  };

  const updateUser = (updated) => {
    localStorage.setItem("user", JSON.stringify(updated));
    setUser(updated);
  };

  return <AuthContext.Provider value={{ user, login, logout, updateUser }}>{children}</AuthContext.Provider>;
}
