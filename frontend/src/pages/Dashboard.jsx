import { useState, useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import apiClient from "../api/client";

const workoutPlan = {
  Monday: ["Squats 4x8", "Romanian Deadlift 3x10", "Leg Press 3x12", "Calf Raises 4x15"],
  Tuesday: ["Bench Press 4x8", "Incline DB Press 3x10", "Cable Flyes 3x12", "Tricep Pushdown 3x12"],
  Wednesday: ["Rest / Light Cardio"],
  Thursday: ["Deadlift 4x6", "Pull-ups 4x8", "Barbell Row 3x10", "Face Pulls 3x15"],
  Friday: ["OHP 4x8", "Lateral Raises 4x12", "Arnold Press 3x10", "Bicep Curls 3x12"],
  Saturday: ["Full Body Accessory + Core"],
  Sunday: ["Rest & Recovery"],
};

const measurementLabels = {
  shoulder_span: "Shoulder joint span / torso span",
  hip_span: "Hip joint span / torso span",
  upper_arm_length: "Upper arm / torso span",
  forearm_length: "Forearm / torso span",
  thigh_length: "Thigh / torso span",
  lower_leg_length: "Lower leg / torso span",
  shoulder_to_hip: "Shoulder joint span / hip joint span",
};

const sourceLabels = {
  two_views: "Front and back",
  front_only: "Front only",
  back_only: "Back only",
};

function PoseMeasurements({ report, status }) {
  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <h2 className="text-zinc-100 font-medium mb-2">Photo measurements</h2>
      {!report ? <p className="text-zinc-400 text-sm" role="status">{status}</p> : (
        <>
          <p className="text-zinc-400 text-sm mb-4">
            Projected joint ratios. Sensitivity ranges show the effect of assumed landmark movement
            up to {100 * report.landmark_perturbation_fraction_of_torso}% of torso span.
          </p>
          <dl className="space-y-4">
            {Object.entries(report.measurements).map(([name, measurement]) => (
              <div key={name} className="border-t border-zinc-800 pt-3">
                <dt className="text-zinc-200 text-sm">{measurementLabels[name] ?? name}</dt>
                <dd className="text-zinc-400 text-sm">
                  {measurement.value == null
                    ? (measurement.reason === "view_disagreement"
                      ? "Withheld because the views disagree"
                      : "Withheld because landmarks could not support this measurement")
                    : `${measurement.value.toFixed(3)} · ${sourceLabels[measurement.status]} · sensitivity ${measurement.sensitivity_range.map(value => value.toFixed(3)).join("–")}`}
                </dd>
              </div>
            ))}
          </dl>
        </>
      )}
    </section>
  );
}

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState("body");
  const [plan, setPlan] = useState(null);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const scanId = searchParams.get("scan");
  const [scan, setScan] = useState(null);
  const [failedScan, setFailedScan] = useState(null);

  useEffect(() => {
    if (!scanId) return;
    const controller = new AbortController();
    apiClient.get(`/predict/${encodeURIComponent(scanId)}`, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error("Scan unavailable");
        return response.json();
      })
      .then(setScan)
      .catch(() => { if (!controller.signal.aborted) setFailedScan(scanId); });
    return () => controller.abort();
  }, [scanId]);

  useEffect(() => {
    const token = localStorage.getItem("token") || localStorage.getItem("access_token");
    if (!token) {
      navigate("/");
      return;
    }
    apiClient.get("/plan")
      .then(async (r) => {
        if (r.status === 401) {
          localStorage.removeItem("token");
          localStorage.removeItem("access_token");
          navigate("/");
          throw new Error("Session expired");
        }
        return r.json();
      })
      .then(data => setPlan(data))
      .catch(() => { });
  }, [navigate]);

  const tl = plan?.timeline;
  const dp = plan?.dietary_plan;
  const report = String(scan?.id) === scanId ? scan.pose_report : null;
  const scanStatus = !scanId
    ? "This dashboard was opened without a photo scan."
    : (String(scan?.id) === scanId || failedScan === scanId)
      ? "Photo measurements are unavailable for this scan."
      : "Loading photo measurements…";

  const tabs = [
    { id: "body", label: "Body Analysis" },
    { id: "diet", label: "Nutrition Protocol" },
    { id: "transformation", label: "Training Protocol" },
  ];

  return (
    <main className="min-h-screen bg-zinc-950 text-white">
      {/* Header */}
      <div className="border-b border-zinc-800 px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-2 h-2 rounded-full bg-emerald-500" />
            <div>
              <h1 className="text-sm font-medium text-zinc-100">Photo Measurements and Training Plan</h1>
              <p className="text-zinc-600 text-xs">
                Training and nutrition suggestions are based on your profile.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">

            <button
              onClick={() => { localStorage.clear(); navigate("/"); }}
              className="px-3 py-1.5 border border-zinc-700 hover:border-zinc-500 text-zinc-400 hover:text-zinc-200 rounded-lg text-xs font-medium uppercase tracking-wide transition-colors"
            >
              New Analysis
            </button>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-zinc-800">
        <div className="max-w-5xl mx-auto px-6 flex">
          {tabs.map(tab => (
            <button key={tab.id} onClick={() => setActiveTab(tab.id)}
              className={`px-5 py-3.5 text-xs font-medium uppercase tracking-wider border-b-2 transition-all ${activeTab === tab.id ? "border-emerald-500 text-emerald-400" : "border-transparent text-zinc-500 hover:text-zinc-300"
                }`}>
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-6 py-8">

        {/* ── Body Analysis ── */}
        {activeTab === "body" && <PoseMeasurements report={report} status={scanStatus} />}

        {/* ── Nutrition Protocol ── */}
        {activeTab === "diet" && !dp && <p role="status">Nutrition suggestions are unavailable.</p>}
        {activeTab === "diet" && dp && (
          <div className="space-y-6">
            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <div className="flex items-center justify-between mb-4">
                <p className="text-zinc-500 text-xs uppercase tracking-wider">Caloric Strategy</p>
                <span className="px-2 py-0.5 border border-zinc-700 rounded text-zinc-400 text-xs">
                  {dp?.caloric_strategy ?? "Recomposition Phase"}
                </span>
              </div>
              <div className="grid grid-cols-3 gap-6">
                {[
                  { label: "Daily Target", value: `${dp?.daily_calories ?? 2800} kcal` },
                  { label: "Adjustment", value: `${dp?.caloric_adjustment > 0 ? "+" : ""}${dp?.caloric_adjustment ?? 200} kcal` },
                  { label: "Hydration", value: `${dp?.water_intake_liters ?? 3.2} L/day` },
                ].map(item => (
                  <div key={item.label}>
                    <p className="text-zinc-500 text-xs uppercase tracking-wider mb-1">{item.label}</p>
                    <p className="text-zinc-100 text-xl font-medium">{item.value}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <p className="text-zinc-500 text-xs uppercase tracking-wider mb-4">Macronutrient Distribution</p>
              <div className="space-y-4">
                {[
                  { name: "Protein", grams: dp?.protein_g ?? 175, pct: 25, color: "bg-emerald-600" },
                  { name: "Carbohydrates", grams: dp?.carbs_g ?? 350, pct: 50, color: "bg-zinc-500" },
                  { name: "Lipids", grams: dp?.fats_g ?? 78, pct: 25, color: "bg-zinc-600" },
                ].map(macro => (
                  <div key={macro.name}>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className="text-zinc-400 uppercase tracking-wider">{macro.name}</span>
                      <span className="text-zinc-500">{macro.grams}g · {macro.pct}%</span>
                    </div>
                    <div className="h-1 bg-zinc-800 rounded-full overflow-hidden">
                      <div className={`h-full ${macro.color} rounded-full`} style={{ width: `${macro.pct * 2}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <p className="text-zinc-500 text-xs uppercase tracking-wider mb-4">Meal Structure</p>
              <div className="space-y-0">
                {[
                  { time: "07:00", meal: "Breakfast", cals: "600 kcal", example: "Oats, eggs, banana" },
                  { time: "10:30", meal: "Mid-Morning", cals: "400 kcal", example: "Greek yogurt, nuts" },
                  { time: "13:00", meal: "Lunch", cals: "700 kcal", example: "Chicken, rice, vegetables" },
                  { time: "16:00", meal: "Pre-Training", cals: "400 kcal", example: "Protein shake, fruit" },
                  { time: "19:30", meal: "Dinner", cals: "700 kcal", example: "Salmon, sweet potato" },
                ].map(item => (
                  <div key={item.time} className="flex items-center gap-4 py-3 border-b border-zinc-800 last:border-0">
                    <span className="text-emerald-600 text-xs font-medium w-12 flex-shrink-0">{item.time}</span>
                    <div className="flex-1">
                      <p className="text-zinc-300 text-xs font-medium">{item.meal}</p>
                      <p className="text-zinc-600 text-xs">{item.example}</p>
                    </div>
                    <span className="text-zinc-500 text-xs">{item.cals}</span>
                  </div>
                ))}
              </div>
              {dp?.diet_reasoning && (
                <p className="text-zinc-600 text-xs mt-4 border-l border-zinc-700 pl-3 leading-relaxed">{dp.diet_reasoning}</p>
              )}
            </div>
          </div>
        )}

        {/* ── Training Protocol ── */}
        {activeTab === "transformation" && !tl && <p role="status">Training suggestions are unavailable.</p>}
        {activeTab === "transformation" && tl && (
          <div className="space-y-6">
            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <div className="flex items-center justify-between mb-1">
                <p className="text-zinc-200 text-sm font-medium">Illustrative Training Schedule</p>

              </div>
              <p className="text-zinc-600 text-xs mb-6">
                {tl?.consistency_impact ?? "Review this schedule as your training progresses."}
              </p>
              <div className="space-y-4">
                {[
                  { label: "Optimistic", months: tl?.total_months_optimistic ?? 14, color: "bg-emerald-600" },
                  { label: "Realistic", months: tl?.total_months_realistic ?? 18, color: "bg-zinc-500" },
                  { label: "Conservative", months: tl?.total_months_conservative ?? 24, color: "bg-zinc-700" },
                ].map(t => (
                  <div key={t.label}>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className="text-zinc-400 uppercase tracking-wider">{t.label}</span>
                      <span className="text-zinc-500">{t.months} months</span>
                    </div>
                    <div className="h-1 bg-zinc-800 rounded-full overflow-hidden">
                      <div className={`h-full ${t.color} rounded-full`} style={{ width: `${(t.months / 24) * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <p className="text-zinc-500 text-xs uppercase tracking-wider mb-4">Phase Breakdown</p>
              <div className="space-y-0">
                {[
                  {
                    num: "01",
                    goal: tl?.phase_1_goal ?? "Cut Phase",
                    months: `Months 1–${tl?.phase_1_months ?? 4}`,
                    desc: "Lose fat first, get lean before building muscle"
                  },
                  {
                    num: "02",
                    goal: tl?.phase_2_goal ?? "Build Phase",
                    months: `Months ${(tl?.phase_1_months ?? 4) + 1}–${(tl?.phase_1_months ?? 4) + (tl?.phase_2_months ?? 10)}`,
                    desc: "Eat more, train hard, pack on muscle mass"
                  },
                  {
                    num: "03",
                    goal: tl?.phase_3_goal ?? "Final Cut",
                    months: `Months ${(tl?.phase_1_months ?? 4) + (tl?.phase_2_months ?? 10) + 1}–${tl?.total_months_realistic ?? 18}`,
                    desc: "Lose the last bit of fat to reveal the physique you built"
                  },
                ].map(p => (
                  <div key={p.num} className="flex gap-4 py-4 border-b border-zinc-800 last:border-0">
                    <span className="text-zinc-700 text-xs font-medium w-6 flex-shrink-0 mt-0.5">{p.num}</span>
                    <div>
                      <div className="flex items-center gap-3 mb-1">
                        <p className="text-zinc-200 text-xs font-medium">{p.goal}</p>
                        <span className="text-zinc-600 text-xs">{p.months}</span>
                      </div>
                      <p className="text-zinc-500 text-xs">{p.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <div className="flex items-center justify-between mb-1">
                <p className="text-zinc-200 text-sm font-medium">Weekly Training Split</p>
                <span className="text-zinc-600 text-xs">5-day PPL</span>
              </div>
              <p className="text-zinc-600 text-xs mb-4">Example weekly schedule</p>
              <div className="space-y-0">
                {Object.entries(workoutPlan).map(([day, exercises]) => (
                  <div key={day} className="py-3 border-b border-zinc-800 last:border-0">
                    <p className="text-zinc-500 text-xs uppercase tracking-wider mb-2">{day}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {exercises.map((ex, i) => (
                        <span key={i} className="px-2 py-1 bg-zinc-800 border border-zinc-700 rounded text-zinc-400 text-xs">{ex}</span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
