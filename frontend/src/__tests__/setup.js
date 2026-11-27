import "@testing-library/jest-dom/vitest";
// recharts' ResponsiveContainer needs ResizeObserver in jsdom
globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
