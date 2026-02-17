import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import ChatArea from "../components/ChatArea";

function MainLayout() {
  return (
    <div className="app-container">

      <div className="app-wrapper">

        <div className="navbar glass">
          <Navbar />
        </div>

        <div className="main-layout">

          <div className="sidebar glass">
            <Sidebar />
          </div>

          <div className="chat-area glass">
            <ChatArea />
          </div>

        </div>

      </div>

    </div>
  );
}

export default MainLayout;