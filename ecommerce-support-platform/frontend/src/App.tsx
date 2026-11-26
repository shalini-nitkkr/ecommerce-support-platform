// import { Navigate, Route, Routes } from "react-router-dom";
// import { RequireRole } from "./components/RouteGuards";
// import AppLayout from "./layouts/AppLayout";
// import AdminLogin from "./pages/auth/AdminLogin";
// import Login from "./pages/auth/Login";
// import Register from "./pages/auth/Register";
// import AdminCustomers from "./pages/admin/AdminCustomers";
// import AdminDashboard from "./pages/admin/AdminDashboard";
// import AdminOrders from "./pages/admin/AdminOrders";
// import AdminTicketDetail from "./pages/admin/AdminTicketDetail";
// import AdminTickets from "./pages/admin/AdminTickets";
// import Escalations from "./pages/admin/Escalations";
// import RefundRequests from "./pages/admin/RefundRequests";
// import ChatPage from "./pages/customer/ChatPage";
// import CreateTicket from "./pages/customer/CreateTicket";
// import Dashboard from "./pages/customer/Dashboard";
// import OrderDetails from "./pages/customer/OrderDetails";
// import Orders from "./pages/customer/Orders";
// import Profile from "./pages/customer/Profile";
// import RefundDetails from "./pages/customer/RefundDetails";
// import TicketDetails from "./pages/customer/TicketDetails";
// import Tickets from "./pages/customer/Tickets";

// export default function App() {
//   return (
//     <Routes>
//       <Route path="/login" element={<Login />} />
//       <Route path="/register" element={<Register />} />
//       <Route path="/admin/login" element={<AdminLogin />} />

//       <Route element={<RequireRole staff={false} />}>
//         <Route element={<AppLayout area="customer" />}>
//           <Route path="/" element={<Dashboard />} />
//           <Route path="/orders" element={<Orders />} />
//           <Route path="/orders/:id" element={<OrderDetails />} />
//           <Route path="/tickets" element={<Tickets />} />
//           <Route path="/tickets/new" element={<CreateTicket />} />
//           <Route path="/tickets/:id" element={<TicketDetails />} />
//           <Route path="/chat" element={<ChatPage />} />
//           <Route path="/chat/:id" element={<ChatPage />} />
//           <Route path="/refunds/:id" element={<RefundDetails />} />
//           <Route path="/profile" element={<Profile />} />
//         </Route>
//       </Route>

//       <Route element={<RequireRole staff />}>
//         <Route element={<AppLayout area="admin" />}>
//           <Route path="/admin" element={<AdminDashboard />} />
//           <Route path="/admin/tickets" element={<AdminTickets />} />
//           <Route path="/admin/tickets/:id" element={<AdminTicketDetail />} />
//           <Route path="/admin/escalations" element={<Escalations />} />
//           <Route path="/admin/refunds" element={<RefundRequests />} />
//           <Route path="/admin/customers" element={<AdminCustomers />} />
//           <Route path="/admin/orders" element={<AdminOrders />} />
//         </Route>
//       </Route>

//       <Route path="*" element={<Navigate to="/" replace />} />
//     </Routes>
//   );
// }
import { Navigate, Route, Routes } from "react-router-dom";
import { RequireRole } from "./components/RouteGuards";
import AppLayout from "./layouts/AppLayout";
import AdminLogin from "./pages/auth/AdminLogin";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import AdminCustomers from "./pages/admin/AdminCustomers";
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminOrders from "./pages/admin/AdminOrders";
import AdminTicketDetail from "./pages/admin/AdminTicketDetail";
import AdminTickets from "./pages/admin/AdminTickets";
import Escalations from "./pages/admin/Escalations";
import RefundRequests from "./pages/admin/RefundRequests";
import ChatPage, { ChatHub } from "./pages/customer/ChatPage";
import CreateTicket from "./pages/customer/CreateTicket";
import Dashboard from "./pages/customer/Dashboard";
import OrderDetails from "./pages/customer/OrderDetails";
import Orders from "./pages/customer/Orders";
import Profile from "./pages/customer/Profile";
import RefundDetails from "./pages/customer/RefundDetails";
import TicketDetails from "./pages/customer/TicketDetails";
import Tickets from "./pages/customer/Tickets";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/admin/login" element={<AdminLogin />} />

      <Route element={<RequireRole staff={false} />}>
        <Route element={<AppLayout area="customer" />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/orders/:id" element={<OrderDetails />} />
          <Route path="/tickets" element={<Tickets />} />
          <Route path="/tickets/new" element={<CreateTicket />} />
          <Route path="/tickets/:id" element={<TicketDetails />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/chat/history" element={<ChatHub />} />
          <Route path="/chat/:id" element={<ChatPage />} />
          <Route path="/refunds/:id" element={<RefundDetails />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
      </Route>

      <Route element={<RequireRole staff />}>
        <Route element={<AppLayout area="admin" />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/tickets" element={<AdminTickets />} />
          <Route path="/admin/tickets/:id" element={<AdminTicketDetail />} />
          <Route path="/admin/escalations" element={<Escalations />} />
          <Route path="/admin/refunds" element={<RefundRequests />} />
          <Route path="/admin/customers" element={<AdminCustomers />} />
          <Route path="/admin/orders" element={<AdminOrders />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}