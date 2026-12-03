const express = require('express');
const path = require('path');
const admin = require('firebase-admin');
const app = express();
const PORT = process.env.PORT || 8080;
const workouts = [
  { id: 'temple-rise', name: 'Temple Rise', category: 'Cardio', minutes: 30, xp: 300 },
  { id: 'core-echo', name: 'Core Echo', category: 'Strength', minutes: 20, xp: 220 },
  { id: 'void-flow', name: 'Void Flow', category: 'Recovery', minutes: 18, xp: 160 }
];
let db = null;
try {
  const serviceAccount = process.env.FIREBASE_SERVICE_ACCOUNT_JSON
    ? JSON.parse(process.env.FIREBASE_SERVICE_ACCOUNT_JSON)
    : null;
  admin.initializeApp(serviceAccount
    ? { credential: admin.credential.cert(serviceAccount), projectId: process.env.FIREBASE_PROJECT_ID }
    : (process.env.FIREBASE_PROJECT_ID ? { projectId: process.env.FIREBASE_PROJECT_ID } : {}));
  db = admin.firestore();
} catch (error) { console.warn('[TRANCE] Firebase unavailable:', error.message); }

app.use(express.json({ limit: '64kb' }));
app.use(express.static(path.join(__dirname, 'public')));
const wrap = data => ({ apiVersion: 'v1', generatedAt: new Date().toISOString(), ...data });

async function signedIn(req, res, next) {
  if (!db) return res.status(503).json(wrap({ error: 'Firebase is not configured.' }));
  const header = req.get('authorization') || '';
  if (!header.startsWith('Bearer ')) return res.status(401).json(wrap({ error: 'Sign in required.' }));
  try { req.user = await admin.auth().verifyIdToken(header.slice(7), true); next(); }
  catch (_) { res.status(401).json(wrap({ error: 'Session expired. Please sign in again.' })); }
}
const records = (uid, name) => db.collection('temple_users').doc(uid).collection(name);

app.get('/api/v1/health', (_req, res) => res.json(wrap({ status: 'healthy', firebase: Boolean(db) })));
app.get('/api/v1/config', (_req, res) => {
  const firebaseConfig = {
    apiKey: process.env.FIREBASE_WEB_API_KEY || '', authDomain: process.env.FIREBASE_AUTH_DOMAIN || '',
    projectId: process.env.FIREBASE_PROJECT_ID || '', storageBucket: process.env.FIREBASE_STORAGE_BUCKET || '',
    messagingSenderId: process.env.FIREBASE_MESSAGING_SENDER_ID || '', appId: process.env.FIREBASE_APP_ID || ''
  };
  res.json(wrap({ firebaseConfig, configured: Object.values(firebaseConfig).every(Boolean) }));
});
app.get('/api/v1/workouts', signedIn, (_req, res) => res.json(wrap({ workouts })));
app.get('/api/v1/dashboard', signedIn, async (req, res, next) => {
  try {
    const [m, s] = await Promise.all([
      records(req.user.uid, 'health_metrics').orderBy('recordedAt', 'desc').limit(20).get(),
      records(req.user.uid, 'workout_sessions').orderBy('completedAt', 'desc').limit(20).get()
    ]);
    const metrics = m.docs.map(x => ({ id: x.id, ...x.data() }));
    const sessions = s.docs.map(x => ({ id: x.id, ...x.data() }));
    res.json(wrap({ workouts, metrics, sessions, totalXp: sessions.reduce((n, x) => n + Number(x.xpAwarded || 0), 0) }));
  } catch (error) { next(error); }
});
app.post('/api/v1/metrics', signedIn, async (req, res, next) => {
  try {
    const allowed = ['weight', 'blood_pressure', 'glucose', 'steps', 'sleep'];
    const type = String(req.body.type || ''); const value = Number(req.body.value);
    if (!allowed.includes(type) || !Number.isFinite(value) || value < 0) return res.status(400).json(wrap({ error: 'Valid type and value required.' }));
    const metric = { type, value, secondaryValue: Number(req.body.secondaryValue) || null, unit: String(req.body.unit || ''), source: 'manual', recordedAt: new Date().toISOString() };
    const saved = await records(req.user.uid, 'health_metrics').add(metric);
    res.status(201).json(wrap({ metric: { id: saved.id, ...metric } }));
  } catch (error) { next(error); }
});
app.post('/api/v1/sessions', signedIn, async (req, res, next) => {
  try {
    const workout = workouts.find(x => x.id === req.body.workoutId);
    if (!workout) return res.status(404).json(wrap({ error: 'Workout not found.' }));
    const session = { workoutId: workout.id, workoutName: workout.name, minutes: workout.minutes, xpAwarded: workout.xp, completedAt: new Date().toISOString() };
    const saved = await records(req.user.uid, 'workout_sessions').add(session);
    res.status(201).json(wrap({ session: { id: saved.id, ...session } }));
  } catch (error) { next(error); }
});
app.delete('/api/v1/me/data', signedIn, async (req, res, next) => {
  try {
    for (const name of ['health_metrics', 'workout_sessions', 'wearable_connections']) {
      const snap = await records(req.user.uid, name).get(); const batch = db.batch();
      snap.docs.forEach(doc => batch.delete(doc.ref)); await batch.commit();
    }
    await db.collection('temple_users').doc(req.user.uid).delete();
    res.json(wrap({ status: 'deleted' }));
  } catch (error) { next(error); }
});
app.use((error, _req, res, _next) => { console.error(error); res.status(500).json(wrap({ error: 'Request could not be completed.' })); });
app.get('*', (req, res) => req.path.startsWith('/api/') ? res.status(404).json(wrap({ error: 'Not found.' })) : res.sendFile(path.join(__dirname, 'public', 'index.html')));
if (require.main === module) app.listen(PORT, () => console.log(`[TRANCE] listening on ${PORT}`));
module.exports = app;
