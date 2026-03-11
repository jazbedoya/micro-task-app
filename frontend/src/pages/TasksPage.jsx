import { useState, useEffect } from "react";
import { useAuth } from "../context/AuthContext";
import api from "../api/client";
import TaskForm from "../components/TaskForm";
import TaskItem from "../components/TaskItem";

export default function TasksPage() {
  const { user, logout } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    try {
      const res = await api.get("/tasks");
      setTasks(res.data);
    } catch {
      // 401 handled by interceptor
    } finally {
      setLoading(false);
    }
  };

  const addTask = async (title) => {
    const res = await api.post("/tasks", { title });
    setTasks([...tasks, res.data]);
  };

  const toggleTask = async (id) => {
    const res = await api.post(`/tasks/${id}/toggle`);
    setTasks(tasks.map((t) => (t.id === id ? res.data : t)));
  };

  const deleteTask = async (id) => {
    await api.delete(`/tasks/${id}`);
    setTasks(tasks.filter((t) => t.id !== id));
  };

  const editTask = async (id, title) => {
    const res = await api.put(`/tasks/${id}`, { title });
    setTasks(tasks.map((t) => (t.id === id ? res.data : t)));
  };

  const pending = tasks.filter((t) => !t.completed).length;

  return (
    <div className="tasks-container">
      <div className="tasks-card">
        <div className="tasks-header">
          <div>
            <h1>Mis Tareas</h1>
            <p className="subtitle">
              {tasks.length === 0
                ? "No tienes tareas aun"
                : `${pending} pendiente${pending !== 1 ? "s" : ""} de ${tasks.length}`}
            </p>
          </div>
          <div className="user-info">
            <span className="user-email">{user?.email}</span>
            <button className="btn-logout" onClick={logout}>
              Salir
            </button>
          </div>
        </div>

        <TaskForm onAdd={addTask} />

        {loading ? (
          <div className="loading">
            <span className="spinner" /> Cargando...
          </div>
        ) : (
          <div className="task-list">
            {tasks.map((task) => (
              <TaskItem
                key={task.id}
                task={task}
                onToggle={toggleTask}
                onDelete={deleteTask}
                onEdit={editTask}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
