import React from 'react';
import { GraduationCap } from 'lucide-react';

export const BrandLogo = ({ compact = false }) => {
    return (<div className="flex items-center gap-2.5 select-none">
      <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-blue-600 via-blue-700 to-slate-900 flex items-center justify-center shadow-md shadow-blue-600/20 text-white">
        <GraduationCap className="h-5 w-5 text-sky-300"/>
      </div>
      {!compact && (<div className="leading-tight">
          <div className="font-extrabold text-base tracking-tight text-slate-900 dark:text-white flex items-center gap-1.5">
            <span>LMS</span>
            <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded-md bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300">
              Free
            </span>
          </div>
          <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
            Learn. Practice. Achieve.
          </div>
        </div>)}
    </div>);
};

