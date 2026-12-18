import { motion } from "motion/react";
import type { ReactNode } from "react";
export default function ReaderFrame({ children }: { children: ReactNode }) {
  return (
    <motion.article
      initial={
        matchMedia("(prefers-reduced-motion: reduce)").matches
          ? false
          : { opacity: 0.65 }
      }
      animate={{ opacity: 1 }}
      transition={{ duration: 0.15 }}
    >
      {children}
    </motion.article>
  );
}
