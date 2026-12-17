import { describe, expect, it } from "vitest";
import "./index";

describe("rclone-drive-panel", () => {
  it("registers custom element", () => {
    expect(customElements.get("rclone-drive-panel")).toBeDefined();
  });
});
