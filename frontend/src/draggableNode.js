// src/draggableNode.js

export const DraggableNode = ({ type, label, icon: Icon }) => {
    const onDragStart = (event, nodeType) => {
      const appData = { nodeType };
      event.target.style.cursor = 'grabbing';
      event.dataTransfer.setData('application/reactflow', JSON.stringify(appData));
      event.dataTransfer.effectAllowed = 'move';
    };

    return (
      <div
        className="
          cursor-grab active:cursor-grabbing
          min-w-[100px] h-[70px]
          flex items-center justify-center flex-col gap-2
          bg-slate-100 dark:bg-surface border border-slate-200 dark:border-border rounded-lg
          hover:bg-slate-200 dark:hover:bg-gray-800 hover:border-primary-500
          transition-all
          px-3 py-2
        "
        onDragStart={(event) => onDragStart(event, type)}
        onDragEnd={(event) => (event.target.style.cursor = 'grab')}
        draggable
      >
        {Icon && <Icon size={20} className="text-primary-500 dark:text-primary-400" />}
        <span className="text-sm text-gray-700 dark:text-gray-100 text-center">{label}</span>
      </div>
    );
  };
