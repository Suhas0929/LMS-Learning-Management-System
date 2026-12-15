import React, { createContext, useContext, useEffect, useState } from 'react';
import api, { clearStoredToken, getStoredToken, storeToken } from '../services/api';

const AuthContext = createContext(undefined);

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [theme, setTheme] = useState(() => {
        return localStorage.getItem('lms_theme') === 'dark' ? 'dark' : 'light';
    });

    useEffect(() => {
        const root = document.documentElement;
        if (theme === 'dark') {
            root.classList.add('dark');
        }
        else {
            root.classList.remove('dark');
        }
        localStorage.setItem('lms_theme', theme);
    }, [theme]);

    const refreshUser = async () => {
        const token = getStoredToken();
        if (!token) {
            setUser(null);
            setLoading(false);
            return;
        }
        try {
            const res = await api.get('/auth/me/');
            const u = res.data.user;
            setUser(u);
            if (u?.theme_pref === 'DARK')
                setTheme('dark');
        }
        catch {
            clearStoredToken();
            setUser(null);
        }
        finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        refreshUser();
    }, []);

    const setAuthSession = (token, nextUser, rememberMe = true) => {
        storeToken(token, rememberMe);
        setUser(nextUser);
    };

    const toggleTheme = () => {
        const next = theme === 'light' ? 'dark' : 'light';
        setTheme(next);
        if (user) {
            api.put('/student/profile/', { theme_pref: next.toUpperCase() }).catch(() => { });
        }
    };

    const logout = async () => {
        try {
            await api.post('/auth/logout/');
        }
        catch {
            // ignore network error on logout
        }
        finally {
            clearStoredToken();
            setUser(null);
        }
    };

    return (<AuthContext.Provider value={{ user, loading, theme, toggleTheme, setAuthSession, refreshUser, logout }}>
      {children}
    </AuthContext.Provider>);
};

export function useAuth() {
    const ctx = useContext(AuthContext);
    if (!ctx)
        throw new Error('useAuth must be used within AuthProvider');
    return ctx;
}

