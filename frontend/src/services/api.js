import axios from 'axios';

const TOKEN_KEY = 'lms_token';

export function getStoredToken() {
    return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
}

export function storeToken(token, rememberMe = true) {
    localStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(TOKEN_KEY);
    if (rememberMe) {
        localStorage.setItem(TOKEN_KEY, token);
    }
    else {
        sessionStorage.setItem(TOKEN_KEY, token);
    }
}

export function clearStoredToken() {
    localStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(TOKEN_KEY);
}

const api = axios.create({
    baseURL: '/api',
    headers: {
        'Content-Type': 'application/json',
    },
});

api.interceptors.request.use((config) => {
    const token = getStoredToken();
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

api.interceptors.response.use((response) => response, (error) => {
    if (error.response?.status === 401) {
        const currentPath = window.location.pathname;
        if (!currentPath.startsWith('/login') &&
            !currentPath.startsWith('/register') &&
            !currentPath.startsWith('/forgot-password')) {
            clearStoredToken();
        }
    }
    return Promise.reject(error);
});

export function safeHref(rawUrl) {
    const s = (rawUrl || '').trim();
    if (!s)
        return '#';
    try {
        const parsed = new URL(s, window.location.origin);
        if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
            return s;
        }
    }
    catch {
        // ignore malformed URL
    }
    return '#';
}

export async function downloadCertificatePdf(certId, verificationId) {
    const res = await api.get(`/certificates/${certId}/pdf/`, { responseType: 'blob' });
    const blobUrl = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
    const a = document.createElement('a');
    a.href = blobUrl;
    a.download = `LMS-Certificate-${verificationId}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(blobUrl);
}

export default api;

