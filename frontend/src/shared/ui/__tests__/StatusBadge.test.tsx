import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PriorityBadge, StatusBadge } from "../StatusBadge";

describe("StatusBadge & PriorityBadge", () => {
  it("affiche le libellé explicite pour chaque statut critique", () => {
    render(
      <div>
        <StatusBadge status="INFO_REQUESTED" />
        <StatusBadge status="APPROVED" />
        <PriorityBadge priority="HIGH" />
      </div>,
    );
    expect(screen.getByText("Info demandée")).toBeInTheDocument();
    expect(screen.getByText("Approuvée")).toBeInTheDocument();
    expect(screen.getByText("Haute")).toBeInTheDocument();
  });
});
