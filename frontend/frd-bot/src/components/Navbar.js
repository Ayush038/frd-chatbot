import { useState, useRef, useEffect } from "react";
import { useAuth } from "../auth/AuthContext";
import { useSession } from "../context/SessionContext";

function Navbar() {

  const { user, logout } = useAuth();
  const { setSessionList, setActiveSessionId } = useSession();

  const [open, setOpen] = useState(false);
  const dropdownRef = useRef(null);

  const handleLogout = () => {
    logout();
    setSessionList([]);
    setActiveSessionId(null);
  };

  // 🔥 Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(event) {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target)
      ) {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () =>
      document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div className="navbar-inner">

      <div className="navbar-logo">
        FRD AI Assistant
      </div>

      <div className="navbar-profile" ref={dropdownRef}>

        <div
          className="profile-trigger"
          onClick={() => setOpen(prev => !prev)}
        >
          {user?.full_name || "User"} ▼
        </div>

        {open && (
          <div className="profile-dropdown">

            <div className="dropdown-user-info">
              <div className="dropdown-name">
                {user?.full_name || "Unknown User"}
              </div>
              <div className="dropdown-username">
                @{user?.username || "username"}
              </div>
            </div>

            <div
              className="dropdown-item logout-item"
              onClick={handleLogout}
            >
              Logout
            </div>

          </div>
        )}

      </div>

    </div>
  );
}

export default Navbar;