// Sample data for the CrashTech design round 1 mockups. All invented:
// the real 2027 challenges are secret and are not here (spec Rule 7.8).
window.CT = {
  event: {
    name: "CrashTech 2027",
    venue: "Technion, Haifa",
    dates: "June 2027 (dates to be announced)",
    hours: 24,
    milestone: "Live",
    left: "14:22:07",
    teams: 32,
    people: 118,
    pitch: "24 hours, a box of hardware, and challenges nobody sees until kickoff. Build what works, measure it, and race the room.",
  },
  schedule: [
    ["Registration opens", "Feb 2027"],
    ["Teams locked", "May 2027"],
    ["Kit pickup", "Day 1, 08:00"],
    ["Kickoff, challenges unsealed", "Day 1, 10:00"],
    ["Hands down", "Day 2, 10:00"],
    ["Judging and podium", "Day 2, 13:00"],
  ],
  kit: ["FPGA board", "Microcontroller board", "Sensor pack", "Display", "Breadboard and wires", "New devices to be announced"],
  sponsors: ["Sponsor A", "Sponsor B", "Sponsor C", "Sponsor D", "Sponsor E", "Sponsor F"],
  // kind: completion | measured | creativity
  challenges: [
    { n: 1, name: "Seven-Segment Clock", kind: "completion", points: 10 },
    { n: 2, name: "Morse Decoder", kind: "completion", points: 30 },
    { n: 3, name: "Ping-Pong Latency", kind: "measured", points: 50, unit: "ms", dir: "lower", bar: "under 2,600 ms", podium: [200, 150, 100] },
    { n: 4, name: "Low-Power Blink", kind: "measured", points: 40, unit: "uA", dir: "lower", bar: "under 900 uA", podium: [150, 100, 50] },
    { n: 5, name: "Heartbeat Monitor", kind: "completion", points: 100 },
    { n: 6, name: "Light Theremin", kind: "creativity", points: 100, podium: [250, 200, 150] },
  ],
  // the team viewing the phone screen
  me: {
    team: "Ground Loop",
    members: ["Noa", "Yuval", "Dana", "Amir"],
    points: 290,
    place: 3,
    next: "Submit your Ping-Pong Latency result before hands down",
    status: {
      1: { state: "done", text: "Done", pts: 10 },
      2: { state: "done", text: "Done", pts: 30 },
      3: { state: "ranked", text: "950 ms, 2nd of 5 under the bar", pts: 200 },
      4: { state: "open", text: "Not submitted" },
      5: { state: "verify", text: "Waiting for a judge to check", pts: "-" },
      6: { state: "later", text: "Judged after the event" },
    },
  },
  standings: [
    { team: "Race Condition", pts: 410, cells: [10, 30, 250, 150, 100, null], fastest: 3 },
    { team: "Pull-Up Crew", pts: 330, cells: [10, 30, 0, 200, 100, null] },
    { team: "Ground Loop", pts: 290, cells: [10, 30, 200, 0, 0, null] },
    { team: "Bit Banshees", pts: 240, cells: [10, 30, 200, 0, 0, null] },
    { team: "Clock Skew", pts: 190, cells: [10, 30, 50, 0, 100, null] },
    { team: "Short Circuit Club", pts: 140, cells: [10, 30, 0, 0, 100, null] },
    { team: "Undefined Behaviour", pts: 90, cells: [10, 30, 0, 50, 0, null] },
    { team: "Flip Flops", pts: 40, cells: [10, 30, 0, 0, 0, null] },
  ],
  race: {
    challenge: "Ping-Pong Latency",
    bar: "2,600 ms",
    rows: [
      ["Race Condition", "410 ms", 250],
      ["Ground Loop", "950 ms", 200],
      ["Bit Banshees", "950 ms", 200],
      ["Clock Skew", "2,400 ms", 50],
      ["Pull-Up Crew", "3,100 ms", 0],
    ],
  },
};
