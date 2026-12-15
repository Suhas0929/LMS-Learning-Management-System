import React, { useEffect, useRef, useState } from 'react';
import api from '../services/api';

export const GoogleLoginButton = ({ rememberMe = true, onSuccess, onError, }) => {
    const btnRef = useRef(null);
    const [clientId, setClientId] = useState('');
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        let mounted = true;
        api
            .get('/auth/config/')
            .then((res) => {
            if (mounted)
                setClientId(res.data?.google_client_id || '');
        })
            .catch(() => { });
        return () => {
            mounted = false;
        };
    }, []);

    useEffect(() => {
        if (!clientId || !btnRef.current)
            return;

        const initGsi = () => {
            if (!window.google?.accounts?.id || !btnRef.current)
                return;
            window.google.accounts.id.initialize({
                client_id: clientId,
                callback: async (resp) => {
                    if (!resp.credential) {
                        onError('Google sign-in did not return a credential.');
                        return;
                    }
                    setBusy(true);
                    try {
                        const res = await api.post('/auth/google/', {
                            credential: resp.credential,
                            remember_me: rememberMe,
                        });
                        onSuccess(res.data.token, res.data.user);
                    }
                    catch (err) {
                        onError(err.response?.data?.error || 'Google login failed.');
                    }
                    finally {
                        setBusy(false);
                    }
                },
            });
            btnRef.current.innerHTML = '';
            window.google.accounts.id.renderButton(btnRef.current, {
                theme: 'outline',
                size: 'large',
                width: btnRef.current.offsetWidth || 340,
                text: 'continue_with',
                shape: 'pill',
            });
        };

        if (window.google?.accounts?.id) {
            initGsi();
            return;
        }

        const existing = document.getElementById('google-gsi-sdk');
        if (existing) {
            existing.addEventListener('load', initGsi);
            return () => existing.removeEventListener('load', initGsi);
        }

        const script = document.createElement('script');
        script.id = 'google-gsi-sdk';
        script.src = 'https://accounts.google.com/gsi/client';
        script.async = true;
        script.defer = true;
        script.onload = initGsi;
        document.head.appendChild(script);
    }, [clientId, rememberMe]);

    if (clientId) {
        return (<div className="space-y-1.5">
        <div ref={btnRef} className="w-full flex justify-center min-h-[42px]"/>
        {busy && <p className="text-center text-xs text-slate-500">Verifying Google account...</p>}
      </div>);
    }

    return (<button type="button" onClick={() => onError('Google Login requires GOOGLE_CLIENT_ID in backend/.env. Add your Google OAuth Web Client ID and restart Django to activate one-click Google sign-in.')} className="w-full py-2.5 px-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-sm font-semibold flex items-center justify-center gap-2.5 transition shadow-sm">
      <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
        <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"/>
        <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24z"/>
        <path fill="#FBBC05" d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14z"/>
        <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96z"/>
      </svg>
      <span>Continue with Google</span>
    </button>);
};

