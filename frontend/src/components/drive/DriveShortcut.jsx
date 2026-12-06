import React from 'react';
import { Link } from 'react-router-dom';
import { FolderOpen } from 'lucide-react';

// A section's own door into its Drive folder (FD, BG, Loans, Salary, a site). Hidden for whoever has no Drive right.
export const DriveShortcut = ({ root, label = 'Drive folder' }) => (
  <Link to={`/drive?root=${encodeURIComponent(root)}`} data-testid={`drive-shortcut-${root.replace(':', '-')}`}
    className="tap-32 inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-bold text-amber-900 transition-colors hover:bg-amber-100">
    <FolderOpen className="h-4 w-4" />{label}
  </Link>
);
