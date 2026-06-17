"use client";

import { motion } from "framer-motion";

export function PageHeader({
  title,
  description,
  meta,
}: {
  title: string;
  description?: string;
  meta?: React.ReactNode;
}) {
  return (
    <motion.header
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between"
    >
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-terminal-text sm:text-2xl">
          {title}
        </h1>
        {description && (
          <p className="mt-1 text-sm text-terminal-text-secondary">{description}</p>
        )}
      </div>
      {meta && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="text-xs font-mono text-terminal-muted"
        >
          {meta}
        </motion.div>
      )}
    </motion.header>
  );
}
