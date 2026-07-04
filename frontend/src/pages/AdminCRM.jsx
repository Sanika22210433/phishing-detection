import { useEffect, useState } from "react";
import axios from "axios";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";

import {
  Users,
  AlertTriangle,
  CheckCircle,
  Activity,
} from "lucide-react";

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

const COLORS = ["#22c55e", "#ef4444"];

export default function AdminCRM() {
  const navigate = useNavigate();

  const [stats, setStats] = useState({
    total_users: 0,
    total_scans: 0,
    total_phishing: 0,
    total_safe: 0,
  });

  const [recentScans, setRecentScans] = useState([]);
  const [loading, setLoading] = useState(true);

  const getHeaders = () => ({
    Authorization: `Bearer ${localStorage.getItem("access_token")}`,
  });

  const loadDashboard = async () => {
    try {
      const token = localStorage.getItem("access_token");

      if (!token) {
        toast.error("Login required");
        navigate("/login");
        return;
      }

      const headers = getHeaders();

      const [statsRes, scansRes] = await Promise.all([
        axios.get("http://localhost:5000/api/admin/stats", { headers }),
        axios.get("http://localhost:5000/api/admin/scans", { headers }),
      ]);

      const scansArray = scansRes.data?.scans || [];

      setStats({
        total_users: statsRes.data?.total_users || 0,
        total_scans: statsRes.data?.total_scans || 0,
        total_phishing: statsRes.data?.total_phishing || 0,
        total_safe: statsRes.data?.total_safe || 0,
      });

      setRecentScans(scansArray.slice(0, 10)); // FIX: show more scans
    } catch (error) {
      console.log("CRM ERROR:", error);

      if (error.response?.status === 401) {
        toast.error("Session expired. Please login again.");
        localStorage.removeItem("access_token");
        navigate("/login");
      } else {
        toast.error("Failed to load dashboard ❌");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
    const interval = setInterval(loadDashboard, 15000);
    return () => clearInterval(interval);
  }, []);

  const pieData = [
    { name: "Safe", value: stats.total_safe },
    { name: "Phishing", value: stats.total_phishing },
  ];

  const barData = [
    { name: "Users", total: stats.total_users },
    { name: "Scans", total: stats.total_scans },
    { name: "Threats", total: stats.total_phishing },
    { name: "Safe", total: stats.total_safe },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-white p-6 md:p-10">

      {/* HEADER */}
      <h2 className="text-4xl font-bold mb-8">CRM Dashboard</h2>

      {loading ? (
        <p className="text-gray-300">Loading dashboard...</p>
      ) : (
        <>
          {/* STATS CARDS */}
          <div className="grid md:grid-cols-4 gap-5 mb-10">

            <StatCard
              icon={<Activity />}
              title="Scans"
              value={stats.total_scans}
              color="bg-blue-600"
              onClick={() => navigate("/crm/scans")}
            />

            <StatCard
              icon={<AlertTriangle />}
              title="Threats"
              value={stats.total_phishing}
              color="bg-red-600"
              onClick={() => navigate("/crm/threats")}
            />

            <StatCard
              icon={<Users />}
              title="Users"
              value={stats.total_users}
              color="bg-purple-600"
              onClick={() => navigate("/crm/users")}
            />

            <StatCard
              icon={<CheckCircle />}
              title="Safe"
              value={stats.total_safe}
              color="bg-green-600"
              onClick={() => navigate("/crm/safe")}
            />

          </div>

          {/* CHARTS */}
          <div className="grid md:grid-cols-2 gap-6 mb-10">

            <div className="bg-slate-900 p-6 rounded-2xl border border-slate-800">
              <h3 className="mb-4 text-lg">Scan Distribution</h3>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={pieData} dataKey="value" outerRadius={90}>
                    {pieData.map((_, index) => (
                      <Cell key={index} fill={COLORS[index]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-slate-900 p-6 rounded-2xl border border-slate-800">
              <h3 className="mb-4 text-lg">System Overview</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={barData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="total" />
                </BarChart>
              </ResponsiveContainer>
            </div>

          </div>

          {/* RECENT SCANS */}
          <div className="bg-slate-900 p-6 rounded-2xl border border-slate-800">
            <h3 className="text-2xl mb-4">Recent Scans</h3>

            {recentScans.length === 0 ? (
              <p>No scans available</p>
            ) : (
              <table className="w-full text-center">
                <thead>
                  <tr className="border-b border-slate-700 text-slate-400">
                    <th>ID</th>
                    <th>Input</th>
                    <th>Result</th>
                    <th>Confidence</th>
                  </tr>
                </thead>

                <tbody>
                  {recentScans.map((scan) => (
                    <tr key={scan.id}>
                      <td>{scan.id}</td>
                      <td className="truncate max-w-[200px]">
                        {scan.input_data}
                      </td>
                      <td className={scan.result === "phishing" ? "text-red-400" : "text-green-400"}>
                        {scan.result}
                      </td>
                      <td>{(scan.confidence * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}
    </div>
  );
}

/* CARD COMPONENT */
function StatCard({ icon, title, value, color, onClick }) {
  return (
    <div
      onClick={onClick}
      className={`${color} p-5 rounded-2xl cursor-pointer hover:scale-105 transition`}
    >
      <p className="text-white/80">{title}</p>
      <h2 className="text-3xl font-bold">{value}</h2>
      <div className="mt-2 opacity-80">{icon}</div>
    </div>
  );
}