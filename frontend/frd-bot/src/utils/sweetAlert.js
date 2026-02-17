import Swal from "sweetalert2";

export const showSuccess = (title, text) => {
  Swal.fire({
    title,
    text,
    icon: "success",
    background: "rgba(20, 20, 30, 0.85)",
    color: "#ffffff",
    backdrop: "rgba(0,0,0,0.6)",
    confirmButtonColor: "#ff6b9d",
    customClass: {
      popup: "glass-alert",
    },
  });
};

export const showError = (title, text) => {
  Swal.fire({
    title,
    text,
    icon: "error",
    background: "rgba(20, 20, 30, 0.85)",
    color: "#ffffff",
    backdrop: "rgba(0,0,0,0.6)",
    confirmButtonColor: "#ff4d4d",
    customClass: {
      popup: "glass-alert",
    },
  });
};