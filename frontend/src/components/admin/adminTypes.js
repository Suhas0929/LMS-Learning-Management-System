import api from '../../services/api';

export const ADMIN_NAV_GROUPS = [
    {
        label: 'Command Center',
        items: [{ key: 'overview', label: 'Overview & Analytics' }],
    },
    {
        label: 'Curriculum & QA',
        items: [
            { key: 'courses', label: 'Courses & Categories' },
            { key: 'lessons', label: 'Modules & Lessons' },
            { key: 'quality', label: 'Content Quality & QA' },
        ],
    },
    {
        label: 'Training & Assessment',
        items: [
            { key: 'students', label: 'Student Directory' },
            { key: 'assessments', label: 'Assessments & Grading' },
            { key: 'coding', label: 'Coding Playground' },
            { key: 'competitions', label: 'Competitions' },
            { key: 'projects', label: 'Project Lab' },
        ],
    },
    {
        label: 'Ecosystem & Career',
        items: [
            { key: 'community', label: 'Community Moderation' },
            { key: 'career', label: 'Career & Smart AI' },
            { key: 'certificates', label: 'Certificates & Audit' },
            { key: 'notifications', label: 'Broadcast Center' },
        ],
    },
    {
        label: 'Governance',
        items: [
            { key: 'reports', label: 'Reports & CSV Exports' },
            { key: 'security', label: 'RBAC, Admins & Settings' },
        ],
    },
];

export const ALL_MODULE_KEYS = ADMIN_NAV_GROUPS.flatMap((g) => g.items);

export async function downloadAuthenticatedCsv(url, filename) {
    const res = await api.get(url, { responseType: 'blob' });
    const blobUrl = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv;charset=utf-8;' }));
    const link = document.createElement('a');
    link.href = blobUrl;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
}

