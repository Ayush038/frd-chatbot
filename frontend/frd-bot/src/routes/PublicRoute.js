import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

function PublicRoute({ children }) {

  const { token } = useAuth();

  if (token) {
    return <Navigate to="/" />;
  }

  return children;
}

export default PublicRoute;