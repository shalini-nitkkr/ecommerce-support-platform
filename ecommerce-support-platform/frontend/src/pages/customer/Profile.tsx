import { useNavigate } from "react-router-dom";
import { KeyValue, PageHeader } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { fmtDate, label } from "../../utils/format";

export default function Profile() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  if (!user) return null;
  return (
    <>
      <PageHeader title="Profile" />
      <div className="card max-w-xl space-y-5 p-5">
        <KeyValue items={[["Name", user.name], ["Email", user.email], ["Account type", label(user.role)], ["Member since", fmtDate(user.created_at)]]} />
        <button className="btn-secondary" onClick={async () => { await logout(); navigate("/login"); }}>Sign out</button>
      </div>
    </>
  );
}
