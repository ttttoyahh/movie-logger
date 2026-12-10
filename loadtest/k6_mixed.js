// Mixed read/write workload for the Movie Logger (used on Day 4).
//
//   60% movie page · 25% search · 10% diary · 5% log a movie
//
// One run = one load level. Example (10 users, 2 minutes):
//   k6 run -e BASE_URL=https://your-server -e VUS=10 -e DURATION=2m \
//          --summary-export results/selfhosted_10vu_run1.json loadtest/k6_mixed.js
//
// Use the SAME client machine, VUS, DURATION and SLEEP for both servers.
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL || "http://localhost:8000";
const THINK = parseFloat(__ENV.SLEEP || "1"); // seconds a "user" waits between clicks

export const options = {
  scenarios: {
    mixed: {
      executor: "constant-vus",
      vus: parseInt(__ENV.VUS || "10"),
      duration: __ENV.DURATION || "2m",
    },
  },
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
  // These thresholds never fail a run. They only make k6 include
  // per-endpoint latency in the --summary-export JSON.
  thresholds: {
    "http_req_duration{name:movie}": ["max>=0"],
    "http_req_duration{name:search}": ["max>=0"],
    "http_req_duration{name:diary}": ["max>=0"],
    "http_req_duration{name:log}": ["max>=0"],
  },
};

const SEARCH_TERMS = [
  "star", "the", "love", "man", "toy", "matrix", "war", "night", "king",
  "dark", "life", "girl", "day", "house", "american", "lord", "lost", "city",
];
const NUM_USERS = 610; // MovieLens small: user ids 1..610

// Runs once before the test: collect real movie ids to request.
export function setup() {
  const ids = new Set();
  for (const term of SEARCH_TERMS) {
    const res = http.get(`${BASE}/api/movies/search?q=${term}&limit=100`);
    if (res.status === 200) res.json().forEach((m) => ids.add(m.id));
  }
  if (ids.size === 0) throw new Error(`No movies returned from ${BASE}. Is the app seeded?`);
  return { movieIds: Array.from(ids) };
}

const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
const randUser = () => 1 + Math.floor(Math.random() * NUM_USERS);

export default function (data) {
  const r = Math.random();
  let res;

  if (r < 0.60) {
    res = http.get(`${BASE}/api/movies/${pick(data.movieIds)}`, { tags: { name: "movie" } });
  } else if (r < 0.85) {
    res = http.get(`${BASE}/api/movies/search?q=${pick(SEARCH_TERMS)}`, { tags: { name: "search" } });
  } else if (r < 0.95) {
    res = http.get(`${BASE}/api/users/${randUser()}/diary`, { tags: { name: "diary" } });
  } else {
    const body = JSON.stringify({
      user_id: randUser(),
      movie_id: pick(data.movieIds),
      rating: 0.5 * (1 + Math.floor(Math.random() * 10)),
      review: "load test",
    });
    res = http.post(`${BASE}/api/logs`, body, {
      headers: { "Content-Type": "application/json" },
      tags: { name: "log" },
    });
  }

  check(res, { "status is 2xx": (x) => x.status >= 200 && x.status < 300 });
  sleep(THINK * (0.5 + Math.random())); // 0.5x–1.5x think time
}
