import { useState } from "react";
import { loginUser } from "../auth/api";
import { useAuth } from "../auth/AuthContext";
import { useNavigate } from "react-router-dom";
import { showSuccess, showError } from "../utils/sweetAlert";

function Login() {

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleLogin = async () => {

    // Optional but recommended validation
    if (!username || !password) {
      showError("Missing Fields", "Please enter both username and password.");
      return;
    }

    try {

      const res = await loginUser(username, password);

      login(res.access_token, res.user);

      await showSuccess("Login Successful", `Welcome back, ${res.user.username}!`);

      navigate("/");

    } catch {
      showError("Login Failed", "Invalid username or password.");
    }
  };

  return (
    <div className="center-screen">

      <div className="auth-card glass">

        <h2>Welcome Back</h2>

        <input
          placeholder="Username"
          value={username}
          onChange={e => setUsername(e.target.value)}
        />

        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={e => setPassword(e.target.value)}
        />

        <button onClick={handleLogin}>
          Login
        </button>

        <div
          className="auth-link"
          onClick={() => navigate("/signup")}
        >
          Create an account
        </div>

      </div>

    </div>
  );
}

export default Login;