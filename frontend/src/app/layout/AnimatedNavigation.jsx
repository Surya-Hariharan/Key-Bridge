import { cn } from "../../shared/ui/class-names.js";
import { IconMenu2, IconX } from "@tabler/icons-react";
import {
  motion,
  AnimatePresence,
  useScroll,
  useMotionValueEvent,
} from "framer-motion";
import React, { useRef, useState } from "react";
import BrandLogo from "../../shared/ui/BrandLogo.jsx";
import { Link, useNavigate } from "react-router-dom";
import { useAuthStore } from "../../features/auth/auth-store.js";

export const Navbar = ({ children, className }) => {
  const ref = useRef(null);
  const { scrollY } = useScroll({
    target: ref,
    offset: ["start start", "end start"],
  });
  const [visible, setVisible] = useState(false);

  useMotionValueEvent(scrollY, "change", (latest) => {
    if (latest > 100) {
      setVisible(true);
    } else {
      setVisible(false);
    }
  });

  return (
    <motion.div
      ref={ref}
      className={cn("fixed inset-x-0 top-5 z-40 w-full", className)}
    >
      {React.Children.map(children, (child) =>
        React.isValidElement(child)
          ? React.cloneElement(child, { visible })
          : child
      )}
    </motion.div>
  );
};

export const NavBody = ({ children, className, visible }) => {
  return (
    <motion.div
      animate={{
        backdropFilter: visible ? "blur(10px)" : "blur(6px)",
        background: visible 
          ? "rgba(17, 24, 39, 0.7)" 
          : "rgba(17, 24, 39, 0.5)",
        boxShadow: visible
          ? "0 0 24px rgba(139, 92, 246, 0.15), 0 1px 1px rgba(0, 0, 0, 0.05), 0 0 0 1px rgba(139, 92, 246, 0.1)"
          : "0 0 12px rgba(139, 92, 246, 0.08)",
        width: visible ? "60%" : "100%",
        y: visible ? 20 : 0,
      }}
      transition={{
        type: "spring",
        stiffness: 200,
        damping: 50,
      }}
      style={{
        minWidth: "900px",
        border: "1px solid rgba(139, 92, 246, 0.2)",
      }}
      className={cn(
        "relative z-[60] mx-auto hidden w-full max-w-7xl flex-row items-center justify-between self-start px-6 py-3 lg:flex rounded-[2.5rem]",
        className
      )}
    >
      {children}
    </motion.div>
  );
};

export const NavItems = ({ items, className, onItemClick }) => {
  const [hovered, setHovered] = useState(null);
  const navigate = useNavigate();
  const { user } = useAuthStore();

  const handleItemClick = (e, item) => {
    // Check if item requires authentication
    if (item.requireAuth && !user) {
      e.preventDefault();
      navigate('/login');
      return;
    }

    // If item has onClick handler, use it
    if (item.onClick) {
      e.preventDefault();
      item.onClick();
      if (onItemClick) {
        onItemClick();
      }
      return;
    }
    
    if (onItemClick) {
      onItemClick();
    }
  };

  return (
    <motion.div
      onMouseLeave={() => setHovered(null)}
      className={cn(
        "absolute inset-0 hidden flex-1 flex-row items-center justify-center space-x-2 text-sm font-medium transition duration-200 lg:flex lg:space-x-2",
        className
      )}
    >
      {items.map((item, idx) => {
        const isInternalLink = item.link.startsWith('/');
        const Component = isInternalLink ? Link : 'a';
        const linkProps = isInternalLink ? { to: item.link } : { href: item.link };
        
        return (
          <Component
            {...linkProps}
            onMouseEnter={() => setHovered(idx)}
            onClick={(e) => handleItemClick(e, item)}
            className="relative px-4 py-2 text-gray-300 hover:text-white transition-colors cursor-pointer"
            key={`link-${idx}`}
          >
            {hovered === idx && (
              <motion.div
                layoutId="hovered"
                className="absolute inset-0 h-full w-full rounded-full bg-purple-500/20"
              />
            )}
            <span className="relative z-20">{item.name}</span>
          </Component>
        );
      })}
    </motion.div>
  );
};

export const MobileNav = ({ children, className, visible }) => {
  return (
    <motion.div
      animate={{
        backdropFilter: visible ? "blur(10px)" : "blur(6px)",
        background: visible 
          ? "rgba(17, 24, 39, 0.7)" 
          : "rgba(17, 24, 39, 0.5)",
        boxShadow: visible
          ? "0 0 24px rgba(139, 92, 246, 0.15), 0 1px 1px rgba(0, 0, 0, 0.05), 0 0 0 1px rgba(139, 92, 246, 0.1)"
          : "none",
        width: visible ? "90%" : "100%",
        paddingRight: visible ? "12px" : "0px",
        paddingLeft: visible ? "12px" : "0px",
        y: visible ? 20 : 0,
      }}
      transition={{
        type: "spring",
        stiffness: 200,
        damping: 50,
      }}
      style={{
        border: "1px solid rgba(139, 92, 246, 0.2)",
      }}
      className={cn(
        "relative z-50 mx-auto flex w-full max-w-[calc(100vw-2rem)] flex-col items-center justify-between px-0 py-2 lg:hidden rounded-[2rem]",
        className
      )}
    >
      {children}
    </motion.div>
  );
};

export const MobileNavHeader = ({ children, className }) => {
  return (
    <div
      className={cn(
        "flex w-full flex-row items-center justify-between px-4",
        className
      )}
    >
      {children}
    </div>
  );
};

export const MobileNavMenu = ({ children, className, isOpen, onClose }) => {
  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          exit={{ opacity: 0, height: 0 }}
          className={cn(
            "w-full flex flex-col items-start justify-start gap-4 px-4 py-6 bg-gray-900/90 backdrop-blur-xl rounded-lg mt-2 border border-purple-500/20",
            className
          )}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
};

export const MobileNavToggle = ({ isOpen, onClick }) => {
  return isOpen ? (
    <IconX className="text-white cursor-pointer" onClick={onClick} />
  ) : (
    <IconMenu2 className="text-white cursor-pointer" onClick={onClick} />
  );
};

export const NavbarLogo = () => {
  return (
    <a
      href="/"
      className="relative z-20 flex items-center space-x-3 px-2 py-1"
    >
      <BrandLogo size="default" />
      <span className="text-xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
        Key-Bridge
      </span>
    </a>
  );
};

export const NavbarButton = ({
  href,
  as: Tag = "a",
  children,
  className,
  variant = "primary",
  ...props
}) => {
  const baseStyles =
    "px-5 py-2 rounded-lg text-sm font-semibold relative cursor-pointer hover:-translate-y-0.5 transition-all duration-200 inline-block text-center";

  const variantStyles = {
    primary:
      "bg-gradient-to-r from-purple-500 to-pink-500 text-white shadow-lg shadow-purple-500/30 hover:shadow-purple-500/50",
    secondary:
      "bg-transparent text-gray-300 border border-purple-500/30 hover:bg-purple-500/10 hover:text-purple-400",
    dark: "bg-gray-900/80 text-white border border-purple-500/20 hover:bg-gray-800/80 shadow-lg",
    gradient:
      "bg-gradient-to-b from-purple-500 to-purple-700 text-white shadow-[0px_2px_0px_0px_rgba(255,255,255,0.2)_inset]",
  };

  return (
    <Tag
      href={href || undefined}
      className={cn(baseStyles, variantStyles[variant], className)}
      {...props}
    >
      {children}
    </Tag>
  );
};
