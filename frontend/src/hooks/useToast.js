import { useContext } from "react";
import { ToastContext } from "../context/ToastContext.jsx";

// const toast = useToast();  toast.success("Saved!")  toast.error("Something failed")
export default function useToast() {
  return useContext(ToastContext);
}
