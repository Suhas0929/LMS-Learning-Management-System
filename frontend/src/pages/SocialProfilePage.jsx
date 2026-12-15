import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, MessageSquare, Search, Send, Settings, UserCheck, UserPlus, Users } from 'lucide-react';
import api, { safeHref } from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { useAuth } from '../context/AuthContext';

export const FriendsPage = () => {
    const { user } = useAuth();
    const [overview, setOverview] = useState({ friends: [], incoming_requests: [], outgoing_requests: [] });
    const [groups, setGroups] = useState([]);
    const [searchCode, setSearchCode] = useState('');
    const [searchResults, setSearchResults] = useState([]);
    const [activePeer, setActivePeer] = useState(null);
    const [activeGroup, setActiveGroup] = useState(null);
    const [messages, setMessages] = useState([]);
    const [msgText, setMsgText] = useState('');
    const [sharedUrl, setSharedUrl] = useState('');
    const [newGroupName, setNewGroupName] = useState('');
    const [feedback, setFeedback] = useState(null);

    const loadAll = () => {
        api.get('/social/friends/').then((r) => setOverview(r.data));
        api.get('/social/groups/').then((r) => setGroups(r.data.groups || []));
    };

    useEffect(() => {
        loadAll();
    }, []);

    const search = async () => {
        if (!searchCode.trim())
            return;
        const res = await api.get('/social/search/', { params: { code: searchCode } });
        setSearchResults(res.data.students || []);
    };

    const sendRequest = async (studentCode) => {
        try {
            const res = await api.post('/social/friends/request/', { student_code: studentCode });
            setFeedback(res.data.message);
            loadAll();
        }
        catch (err) {
            setFeedback(err.response?.data?.error || 'Could not send request.');
        }
    };

    const respond = async (fid, action) => {
        await api.post(`/social/friends/${fid}/`, { action });
        loadAll();
    };

    const openChat = async (peer) => {
        setActiveGroup(null);
        setActivePeer(peer);
        const res = await api.get(`/social/messages/${peer.user_id}/`);
        setMessages(res.data.messages || []);
    };

    const openGroup = async (grp) => {
        setActivePeer(null);
        setActiveGroup(grp);
        const res = await api.get(`/social/groups/${grp.group_id}/messages/`);
        setMessages(res.data.messages || []);
    };

    const sendMessage = async (e) => {
        e.preventDefault();
        if (!msgText.trim())
            return;
        if (activePeer) {
            await api.post(`/social/messages/${activePeer.user_id}/`, {
                message_text: msgText,
                shared_url: sharedUrl || undefined,
            });
            const res = await api.get(`/social/messages/${activePeer.user_id}/`);
            setMessages(res.data.messages || []);
        }
        else if (activeGroup) {
            await api.post(`/social/groups/${activeGroup.group_id}/messages/`, {
                message_text: msgText,
                shared_url: sharedUrl || undefined,
            });
            const res = await api.get(`/social/groups/${activeGroup.group_id}/messages/`);
            setMessages(res.data.messages || []);
        }
        setMsgText('');
        setSharedUrl('');
    };

    const createGroup = async () => {
        if (!newGroupName.trim())
            return;
        await api.post('/social/groups/', { name: newGroupName, description: 'LMS Peer Study Group' });
        setNewGroupName('');
        loadAll();
    };

    return (<DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-extrabold flex items-center gap-2">
              <Users className="h-6 w-6 text-blue-600"/> Friends & Study Discussions
            </h1>
            <p className="text-sm text-slate-500">Connect using unique LMS Student IDs (e.g. {user?.student_code}).</p>
          </div>
          {feedback && <span className="px-3 py-1.5 rounded-xl bg-blue-50 text-blue-700 text-xs font-semibold">{feedback}</span>}
        </div>

        {/* Search by LMS Student ID */}
        <div className="lms-card p-4 space-y-3">
          <div className="flex gap-2">
            <div className="flex-1 flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
              <Search className="h-4 w-4 text-slate-400"/>
              <input value={searchCode} onChange={(e) => setSearchCode(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && search()} placeholder="Search students by LMS ID (e.g. LMS-2026-10002) or name..." className="w-full bg-transparent text-sm focus:outline-none"/>
            </div>
            <button onClick={search} className="px-5 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
              Find Student
            </button>
          </div>
          {searchResults.length > 0 && (<div className="grid sm:grid-cols-2 gap-2 pt-2">
              {searchResults.map((s) => (<div key={s.user_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 flex items-center justify-between text-xs">
                  <div>
                    <Link to={`/u/${s.student_code}`} className="font-bold hover:text-blue-600 flex items-center gap-1">
                      {s.first_name} {s.last_name} <ExternalLink className="h-3 w-3 opacity-60"/>
                    </Link>
                    <div className="text-slate-400">{s.student_code} • {s.total_xp} XP</div>
                  </div>
                  <button onClick={() => sendRequest(s.student_code)} className="px-3 py-1.5 rounded-lg bg-blue-600 text-white font-semibold flex items-center gap-1">
                    <UserPlus className="h-3.5 w-3.5"/> Add
                  </button>
                </div>))}
            </div>)}
        </div>

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Friends & Groups List */}
          <div className="lg:col-span-5 space-y-5">
            {overview.incoming_requests.length > 0 && (<div className="lms-card p-4 space-y-2.5">
                <h3 className="text-xs font-bold uppercase text-amber-600">Incoming Requests</h3>
                {overview.incoming_requests.map((r) => (<div key={r.friendship_id} className="flex items-center justify-between text-xs p-2 rounded-xl bg-amber-50 dark:bg-amber-950/30">
                    <div>
                      <strong>{r.first_name} {r.last_name}</strong> ({r.student_code})
                    </div>
                    <div className="flex gap-1.5">
                      <button onClick={() => respond(r.friendship_id, 'ACCEPT')} className="px-2.5 py-1 rounded-lg bg-green-600 text-white">Accept</button>
                      <button onClick={() => respond(r.friendship_id, 'REJECT')} className="px-2.5 py-1 rounded-lg bg-slate-200 text-slate-700">Decline</button>
                    </div>
                  </div>))}
              </div>)}

            <div className="lms-card p-4 space-y-3">
              <h3 className="font-bold text-sm flex items-center gap-1.5">
                <UserCheck className="h-4 w-4 text-green-600"/> Friends ({overview.friends.length})
              </h3>
              {overview.friends.length === 0 ? (<p className="text-xs text-slate-500">No friends added yet. Search by LMS Student ID above!</p>) : (<div className="space-y-2">
                  {overview.friends.map((f) => (<button key={f.user_id} onClick={() => openChat(f)} className={`w-full text-left p-2.5 rounded-xl flex items-center justify-between text-xs border transition ${activePeer?.user_id === f.user_id
                    ? 'bg-blue-50 border-blue-300 dark:bg-blue-950/40'
                    : 'border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/40'}`}>
                      <div className="flex items-center gap-2">
                        <span className={`h-2.5 w-2.5 rounded-full ${f.is_online ? 'bg-green-500' : 'bg-slate-300'}`}/>
                        <div>
                          <div className="font-bold">{f.first_name} {f.last_name}</div>
                          <div className="text-[11px] text-slate-400 flex items-center gap-2">
                            <span>{f.student_code}</span>
                            <Link to={`/u/${f.student_code}`} onClick={(e) => e.stopPropagation()} className="text-blue-600 hover:underline">
                              Profile
                            </Link>
                          </div>
                        </div>
                      </div>
                      <MessageSquare className="h-4 w-4 text-blue-600"/>
                    </button>))}
                </div>)}
            </div>

            <div className="lms-card p-4 space-y-3">
              <h3 className="font-bold text-sm">Study Groups</h3>
              <div className="flex gap-2">
                <input placeholder="New study group name" value={newGroupName} onChange={(e) => setNewGroupName(e.target.value)} className="flex-1 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                <button onClick={createGroup} className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold">
                  Create
                </button>
              </div>
              <div className="space-y-1.5">
                {groups.map((g) => (<button key={g.group_id} onClick={() => openGroup(g)} className={`w-full text-left p-2.5 rounded-xl text-xs border ${activeGroup?.group_id === g.group_id
                ? 'bg-blue-50 border-blue-300 dark:bg-blue-950/40'
                : 'border-slate-100 dark:border-slate-800'}`}>
                    <div className="font-bold">{g.name}</div>
                    <div className="text-[11px] text-slate-400">{g.member_count} members</div>
                  </button>))}
              </div>
            </div>
          </div>

          {/* Messaging Pane */}
          <div className="lg:col-span-7 lms-card p-5 flex flex-col h-[500px]">
            {!activePeer && !activeGroup ? (<div className="flex-1 flex items-center justify-center text-sm text-slate-400">
                Select a friend or study group to start messaging & sharing resources.
              </div>) : (<>
                <div className="pb-3 border-b border-slate-100 dark:border-slate-800 font-bold text-sm">
                  {activePeer
                ? `Chat with ${activePeer.first_name} ${activePeer.last_name}`
                : `Group: ${activeGroup.name}`}
                </div>
                <div className="flex-1 overflow-y-auto py-4 space-y-2.5">
                  {messages.map((m) => {
                const isMine = m.sender_id === user?.user_id;
                return (<div key={m.message_id} className={`flex ${isMine ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[75%] rounded-2xl px-3.5 py-2 text-xs space-y-1 ${isMine
                        ? 'bg-blue-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100'}`}>
                          {!isMine && <div className="font-bold text-[10px] opacity-75">{m.sender_name || m.first_name}</div>}
                          <div>{m.message_text}</div>
                          {m.shared_url && (<a href={safeHref(m.shared_url)} target="_blank" rel="noopener noreferrer" className="underline block text-[11px]">
                              {m.shared_url}
                            </a>)}
                        </div>
                      </div>);
            })}
                </div>
                <form onSubmit={sendMessage} className="pt-3 border-t border-slate-100 dark:border-slate-800 space-y-2">
                  <input placeholder="Share learning resource URL (optional)" value={sharedUrl} onChange={(e) => setSharedUrl(e.target.value)} className="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs"/>
                  <div className="flex gap-2">
                    <input placeholder="Type a message..." value={msgText} onChange={(e) => setMsgText(e.target.value)} className="flex-1 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
                    <button className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold flex items-center gap-1">
                      <Send className="h-3.5 w-3.5"/> Send
                    </button>
                  </div>
                </form>
              </>)}
          </div>
        </div>
      </div>
    </DashboardLayout>);
};

export const SettingsPage = () => {
    const { theme, toggleTheme } = useAuth();
    return (<DashboardLayout>
      <div className="max-w-2xl space-y-5">
        <h1 className="text-2xl font-extrabold flex items-center gap-2">
          <Settings className="h-6 w-6 text-blue-600"/> Account Settings
        </h1>
        <div className="lms-card p-6 flex items-center justify-between">
          <div>
            <div className="font-bold text-sm">Appearance Theme</div>
            <div className="text-xs text-slate-500">Switch between Light Mode and Dark Mode across LMS.</div>
          </div>
          <button onClick={toggleTheme} className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-semibold">
            Current: {theme.toUpperCase()} (Switch)
          </button>
        </div>
      </div>
    </DashboardLayout>);
};

