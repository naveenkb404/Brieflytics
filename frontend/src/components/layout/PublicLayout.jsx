import React from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Footer } from './Footer';

/**
 * Public-facing layout used for Landing, About, and Sign In pages.
 */
export function PublicLayout({ children }) {
  return (
    <div className="relative flex min-h-screen flex-col bg-[#060914] text-slate-100">
      {/* Subtle midnight ambient depth */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
      >
        <div className="absolute -top-40 left-1/4 h-[480px] w-[480px] rounded-full bg-indigo-950/35 blur-3xl" />
        <div className="absolute top-1/3 right-1/4 h-[380px] w-[380px] rounded-full bg-cyan-950/25 blur-3xl" />
      </div>

      <Navbar />
      <main className="flex-1">{children || <Outlet />}</main>
      <Footer />
    </div>
  );
}
