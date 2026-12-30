// @vitest-environment jsdom
import { test, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { Queue } from "./main";
test("provider failure is explicit", async () => {
  vi.stubGlobal("fetch", async () => new Response("", { status: 503 }));
  render(
    <MemoryRouter>
      <QueryClientProvider
        client={
          new QueryClient({ defaultOptions: { queries: { retry: false } } })
        }
      >
        <Queue />
      </QueryClientProvider>
    </MemoryRouter>,
  );
  expect((await screen.findByRole("alert")).textContent).toContain("503");
});
