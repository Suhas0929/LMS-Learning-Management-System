import React, { useEffect, useState } from 'react';
import { GitPullRequest, Lock, MessageSquarePlus, Plus, } from 'lucide-react';
import api from '../services/api';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { useAuth } from '../context/AuthContext';

export const PeerReviewPage = () => {
    const { user } = useAuth();
    const [reviews, setReviews] = useState([]);
    const [peers, setPeers] = useState([]);
    const [active, setActive] = useState(null);
    const [comments, setComments] = useState([]);
    const [notice, setNotice] = useState(null);

    // New Submission Modal
    const [createOpen, setCreateOpen] = useState(false);
    const [newForm, setNewForm] = useState({
        title: '',
        language: 'python',
        visibility: 'PEER_POOL',
        assigned_reviewer_id: '',
        description: '',
        code_text: '',
    });

    // Line Comment state
    const [selectedLine, setSelectedLine] = useState(null);
    const [commentText, setCommentText] = useState('');
    const [verdict, setVerdict] = useState('SUGGESTION');

    const loadList = async () => {
        const res = await api.get('/peer-reviews/');
        const list = res.data.reviews || [];
        setReviews(list);
        setPeers(res.data.peers || []);
        if (list.length > 0 && !active) {
            openReview(list[0].review_req_id);
        }
    };

    const openReview = async (id) => {
        const res = await api.get(`/peer-reviews/${id}/`);
        setActive(res.data.review);
        setComments(res.data.comments || []);
        setSelectedLine(null);
    };

    useEffect(() => {
        loadList();
    }, []);

    const submitNewReview = async (e) => {
        e.preventDefault();
        try {
            const res = await api.post('/peer-reviews/create/', newForm);
            setCreateOpen(false);
            setNewForm({ title: '', language: 'python', visibility: 'PEER_POOL', assigned_reviewer_id: '', description: '', code_text: '' });
            setNotice(res.data.message);
            await loadList();
            if (res.data.review_req_id)
                openReview(res.data.review_req_id);
        }
        catch (err) {
            setNotice(err.response?.data?.error || 'Could not create review request.');
        }
    };

    const postComment = async (e) => {
        e.preventDefault();
        if (!active || !commentText.trim())
            return;
        try {
            const res = await api.post(`/peer-reviews/${active.review_req_id}/`, {
                line_number: selectedLine,
                comment_text: commentText,
                verdict,
            });
            setCommentText('');
            setNotice(res.data.xp_gained
                ? `Review posted! +${res.data.xp_gained} XP participation reward earned!`
                : 'Review feedback posted!');
            await openReview(active.review_req_id);
            loadList();
        }
        catch (err) {
            setNotice(err.response?.data?.error || 'Could not post comment.');
        }
    };

    const codeLines = String(active?.code_text || '').split('\n');

    return (<DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-sky-400">
              Collaborative Developer Training • +25 XP per Review
            </span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2 mt-1">
              <GitPullRequest className="h-6 w-6 text-blue-600"/> Peer Code Review
            </h1>
          </div>
          <button onClick={() => setCreateOpen(true)} className="px-4 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center gap-1.5 w-fit">
            <Plus className="h-4 w-4"/> Submit Code for Review
          </button>
        </div>

        {notice && (<div className="p-3.5 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-sm text-blue-800 dark:text-sky-300 flex justify-between">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)} className="text-xs font-bold underline">Dismiss</button>
          </div>)}

        <div className="grid lg:grid-cols-12 gap-6">
          {/* Review Queue */}
          <div className="lg:col-span-4 space-y-3">
            {reviews.map((r) => (<button key={r.review_req_id} onClick={() => openReview(r.review_req_id)} className={`w-full text-left lms-card p-4 space-y-2 border-2 transition ${active?.review_req_id === r.review_req_id ? 'border-blue-600' : 'border-transparent hover:border-slate-300'}`}>
                <div className="flex items-center justify-between text-[10px] font-bold">
                  <span className={`px-2 py-0.5 rounded ${r.status === 'APPROVED'
                ? 'bg-green-100 text-green-700'
                : r.status === 'CHANGES_REQUESTED'
                    ? 'bg-rose-100 text-rose-700'
                    : 'bg-amber-100 text-amber-800'}`}>
                    {r.status}
                  </span>
                  <span className="flex items-center gap-1 text-slate-400">
                    {r.visibility === 'PRIVATE_ASSIGNED' && <Lock className="h-3 w-3"/>}
                    {r.language.toUpperCase()}
                  </span>
                </div>
                <div className="font-bold text-sm">{r.title}</div>
                <div className="text-xs text-slate-500">
                  By {r.author_name} ({r.author_code}) • {r.comment_count} comments
                </div>
              </button>))}
          </div>

          {/* Code Viewer & Line-by-Line Review */}
          {active && (<div className="lg:col-span-8 space-y-5">
              <div className="lms-card p-5 space-y-3">
                <div className="flex flex-wrap justify-between items-start gap-2">
                  <div>
                    <h2 className="text-lg font-extrabold">{active.title}</h2>
                    <div className="text-xs text-slate-500">
                      Author: <strong>{active.author_name}</strong> • Visibility: <strong>{active.visibility}</strong>
                    </div>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-xs font-bold">
                    {active.status}
                  </span>
                </div>
                {active.description && <p className="text-xs text-slate-600 dark:text-slate-300">{active.description}</p>}

                <div className="rounded-xl overflow-hidden border border-slate-700 bg-slate-950 text-xs font-mono">
                  <div className="px-3 py-1.5 bg-slate-900 text-slate-400 text-[11px] flex justify-between">
                    <span>Click any line number to attach a line-specific comment</span>
                    <span>{selectedLine ? `Selected Line ${selectedLine}` : 'General comment'}</span>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-slate-900">
                    {codeLines.map((line, i) => {
                const ln = i + 1;
                const lineComments = comments.filter((c) => c.line_number === ln);
                return (<div key={ln}>
                          <div onClick={() => setSelectedLine(ln === selectedLine ? null : ln)} className={`flex cursor-pointer hover:bg-slate-800/70 ${selectedLine === ln ? 'bg-blue-950/70' : ''}`}>
                            <span className="w-10 px-2 py-1 text-right text-slate-500 select-none border-r border-slate-800">
                              {ln}
                            </span>
                            <pre className="px-3 py-1 text-sky-100 overflow-x-auto flex-1">{line || ' '}</pre>
                          </div>
                          {lineComments.map((lc) => (<div key={lc.comment_id} className="bg-amber-950/40 border-l-4 border-amber-400 px-4 py-2 text-[11px] font-sans text-amber-100">
                              <strong>Line {ln} • {lc.reviewer_name} ({lc.verdict}):</strong> {lc.comment_text}
                            </div>))}
                        </div>);
            })}
                  </div>
                </div>
              </div>

              {/* Add Feedback / Approve / Request Changes */}
              <form onSubmit={postComment} className="lms-card p-5 space-y-3">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <h3 className="font-bold text-sm flex items-center gap-1.5">
                    <MessageSquarePlus className="h-4 w-4 text-blue-600"/>
                    {selectedLine ? `Comment on Line ${selectedLine}` : 'Add General Review Comment'}
                  </h3>
                  <select value={verdict} onChange={(e) => setVerdict(e.target.value)} className="lms-input text-xs w-auto">
                    <option value="COMMENT">Comment</option>
                    <option value="SUGGESTION">Suggest Improvement</option>
                    {active.author_id !== user?.user_id && <option value="APPROVE">Approve Code</option>}
                    {active.author_id !== user?.user_id && <option value="REQUEST_CHANGES">Request Changes</option>}
                  </select>
                </div>
                <textarea rows={3} value={commentText} onChange={(e) => setCommentText(e.target.value)} placeholder="Share constructive feedback, complexity improvements, or edge-case checks..." className="lms-input text-sm" required/>
                <div className="flex justify-end">
                  <button type="submit" className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold">
                    Post Review Feedback
                  </button>
                </div>
              </form>

              {/* Review History */}
              <div className="lms-card p-5 space-y-3">
                <h3 className="font-bold text-sm">Review History ({comments.length})</h3>
                {comments.length === 0 ? (<p className="text-xs text-slate-400">No comments yet. Be the first peer reviewer!</p>) : (<div className="space-y-2.5">
                    {comments.map((c) => (<div key={c.comment_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 text-xs space-y-1">
                        <div className="flex justify-between font-bold">
                          <span>
                            {c.reviewer_name} ({c.reviewer_code}) {c.line_number ? `• Line ${c.line_number}` : ''}
                          </span>
                          <span className={`px-2 py-0.5 rounded text-[10px] ${c.verdict === 'APPROVE'
                        ? 'bg-green-100 text-green-700'
                        : c.verdict === 'REQUEST_CHANGES'
                            ? 'bg-rose-100 text-rose-700'
                            : 'bg-blue-100 text-blue-700'}`}>
                            {c.verdict}
                          </span>
                        </div>
                        <p className="text-slate-600 dark:text-slate-300">{c.comment_text}</p>
                      </div>))}
                  </div>)}
              </div>
            </div>)}
        </div>

        {/* Submit Code Modal */}
        {createOpen && (<div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
            <form onSubmit={submitNewReview} className="lms-card max-w-xl w-full p-6 space-y-3">
              <div className="flex justify-between items-center">
                <h2 className="text-lg font-extrabold">Submit Code for Peer Review</h2>
                <button type="button" onClick={() => setCreateOpen(false)} className="text-xs font-bold text-slate-500">Close</button>
              </div>
              <input value={newForm.title} onChange={(e) => setNewForm({ ...newForm, title: e.target.value })} placeholder="Submission Title (e.g. Oracle Pagination Query)" className="lms-input text-sm" required/>
              <div className="grid grid-cols-2 gap-3">
                <select value={newForm.language} onChange={(e) => setNewForm({ ...newForm, language: e.target.value })} className="lms-input text-xs">
                  {['python', 'javascript', 'java', 'c', 'cpp', 'sql', 'html', 'css'].map((l) => (<option key={l} value={l}>{l.toUpperCase()}</option>))}
                </select>
                <select value={newForm.visibility} onChange={(e) => setNewForm({ ...newForm, visibility: e.target.value })} className="lms-input text-xs">
                  <option value="PEER_POOL">Open Peer Pool</option>
                  <option value="FRIENDS">Friends Only</option>
                  <option value="PRIVATE_ASSIGNED">Private (Assigned Reviewer)</option>
                </select>
              </div>
              <select value={newForm.assigned_reviewer_id} onChange={(e) => setNewForm({ ...newForm, assigned_reviewer_id: e.target.value })} className="lms-input text-xs">
                <option value="">Optional: Assign Specific Peer Reviewer</option>
                {peers.map((p) => (<option key={p.user_id} value={p.user_id}>{p.first_name} {p.last_name} ({p.student_code})</option>))}
              </select>
              <input value={newForm.description} onChange={(e) => setNewForm({ ...newForm, description: e.target.value })} placeholder="What should reviewers check?" className="lms-input text-xs"/>
              <textarea rows={6} value={newForm.code_text} onChange={(e) => setNewForm({ ...newForm, code_text: e.target.value })} placeholder="Paste your code snippet here..." className="w-full font-mono text-xs p-3 rounded-xl bg-slate-900 text-sky-200 border border-slate-700" required/>
              <button type="submit" className="w-full py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold">
                Publish Review Request
              </button>
            </form>
          </div>)}
      </div>
    </DashboardLayout>);
};

