import { useState } from "react";

export default function TaskItem({ task, onToggle, onDelete, onEdit }) {
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState(task.title);

  const handleSave = () => {
    if (editTitle.trim() && editTitle.trim() !== task.title) {
      onEdit(task.id, editTitle.trim());
    }
    setEditing(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") handleSave();
    if (e.key === "Escape") {
      setEditTitle(task.title);
      setEditing(false);
    }
  };

  return (
    <div className={`task-item ${task.completed ? "completed" : ""}`}>
      <button
        className="task-check"
        onClick={() => onToggle(task.id)}
        title={task.completed ? "Marcar pendiente" : "Marcar completada"}
      >
        {task.completed ? "\u2705" : "\u2B55"}
      </button>

      {editing ? (
        <input
          className="task-edit-input"
          value={editTitle}
          onChange={(e) => setEditTitle(e.target.value)}
          onBlur={handleSave}
          onKeyDown={handleKeyDown}
          autoFocus
        />
      ) : (
        <span
          className="task-title"
          onDoubleClick={() => setEditing(true)}
        >
          {task.title}
        </span>
      )}

      <div className="task-actions">
        {!editing && (
          <button
            className="btn-edit"
            onClick={() => setEditing(true)}
            title="Editar"
          >
            ✏️
          </button>
        )}
        <button
          className="btn-delete"
          onClick={() => onDelete(task.id)}
          title="Eliminar"
        >
          🗑️
        </button>
      </div>
    </div>
  );
}
