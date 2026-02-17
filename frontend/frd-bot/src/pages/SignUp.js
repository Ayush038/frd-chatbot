import { useState } from "react";
import { signupUser } from "../auth/api";
import { useNavigate } from "react-router-dom";
import { showSuccess, showError } from "../utils/sweetAlert";

function Signup() {

  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    password: ""
  });

  const navigate = useNavigate();

  const handleSignup = async () => {

    // Basic validation
    const emptyField = Object.values(form).some(value => !value.trim());

    if (emptyField) {
      showError("Missing Fields", "Please fill in all fields.");
      return;
    }

    try {

      await signupUser(form);

      await showSuccess(
        "Account Created",
        "Your account has been successfully created."
      );

      navigate("/login");

    } catch {
      showError("Signup Failed", "Username or email may already exist.");
    }
  };

  return (
    <div className="center-screen">

      <div className="auth-card glass">

        <h2>Create Account</h2>

        {Object.keys(form).map(key => (
          <input
            key={key}
            type={key === "password" ? "password" : "text"}
            placeholder={key.replace("_", " ")}
            value={form[key]}
            onChange={e =>
              setForm({ ...form, [key]: e.target.value })
            }
          />
        ))}

        <button onClick={handleSignup}>
          Sign Up
        </button>

        <div
          className="auth-link"
          onClick={() => navigate("/login")}
        >
          Already have an account?
        </div>

      </div>

    </div>
  );
}

export default Signup;