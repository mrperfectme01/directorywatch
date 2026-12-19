"use client";
import { DataGrid, GridColDef } from "@mui/x-data-grid";
import { Box, Button, Chip, Stack, Tooltip, Typography } from "@mui/material";
import type { Listing } from "@/lib/api";

const REASON_LABEL: Record<string, string> = {
  NOT_IN_NPPES: "Not in NPPES",
  NPI_DEACTIVATED: "NPI deactivated",
  NPI_CHECK_DIGIT_FAIL: "Bad check digit",
  ADDRESS_MOVED: "Address moved",
  NOT_MEDICARE_ENROLLED: "Not enrolled",
  NO_BILLING_ACTIVITY: "No billing",
  NO_CLAIMS_12M: "No claims 12m",
};

function riskColor(r: number) {
  return r >= 0.8 ? "#b4462b" : r >= 0.65 ? "#e0a03a" : "#2f7d8c";
}

export default function ReviewQueue({
  rows,
  onDecide,
}: {
  rows: Listing[];
  onDecide: (id: string, d: "accept" | "reject") => void;
}) {
  const columns: GridColDef<Listing>[] = [
    {
      field: "risk",
      headerName: "Risk",
      width: 80,
      renderCell: ({ value }) => (
        <Typography fontWeight={700} color={riskColor(value)} fontSize={14} lineHeight="52px">
          {value.toFixed(2)}
        </Typography>
      ),
    },
    {
      field: "name",
      headerName: "Provider",
      flex: 1,
      minWidth: 170,
      renderCell: ({ row }) => (
        <Box sx={{ lineHeight: 1.25, py: 0.75 }}>
          <Typography fontSize={13} fontWeight={600}>{row.name}</Typography>
          <Typography fontSize={11} color="text.secondary">{row.specialty_text}</Typography>
        </Box>
      ),
    },
    { field: "plan", headerName: "Plan", width: 170 },
    {
      field: "npi",
      headerName: "NPI",
      width: 125,
      renderCell: ({ row }) => (
        <Typography fontSize={13} fontFamily="monospace" lineHeight="52px" color={row.npi && !row.npi_valid ? "secondary.main" : undefined}>
          {row.npi ?? "—"}
        </Typography>
      ),
    },
    {
      field: "address",
      headerName: "Listed address",
      flex: 1,
      minWidth: 180,
      renderCell: ({ row }) => (
        <Tooltip title={row.nppes_address ? `NPPES: ${row.nppes_address}` : "No NPPES match"}>
          <Typography fontSize={13} lineHeight="52px">{`${row.address}, ${row.city} ${row.zip}`}</Typography>
        </Tooltip>
      ),
    },
    {
      field: "reasons",
      headerName: "Reason codes",
      flex: 1.3,
      minWidth: 240,
      sortable: false,
      renderCell: ({ row }) => (
        <Stack direction="row" spacing={0.5} sx={{ height: "100%", alignItems: "center", flexWrap: "wrap" }}>
          {row.reasons.map((r) => (
            <Chip key={r} label={REASON_LABEL[r] ?? r} size="small" variant="outlined" />
          ))}
        </Stack>
      ),
    },
    {
      field: "decision",
      headerName: "Steward decision",
      width: 190,
      sortable: false,
      renderCell: ({ row }) =>
        row.decision ? (
          <Chip
            sx={{ mt: 1.5 }}
            label={row.decision === "accept" ? "Confirmed ghost" : "False positive"}
            color={row.decision === "accept" ? "secondary" : "default"}
            size="small"
          />
        ) : (
          <Stack direction="row" spacing={1} sx={{ height: "100%", alignItems: "center" }}>
            <Button size="small" variant="contained" color="secondary" onClick={() => onDecide(row.listing_id, "accept")}>
              Accept
            </Button>
            <Button size="small" variant="outlined" onClick={() => onDecide(row.listing_id, "reject")}>
              Reject
            </Button>
          </Stack>
        ),
    },
  ];

  return (
    <DataGrid
      rows={rows}
      columns={columns}
      getRowId={(r) => r.listing_id}
      rowHeight={52}
      disableRowSelectionOnClick
      initialState={{ pagination: { paginationModel: { pageSize: 10 } } }}
      pageSizeOptions={[10, 25, 50]}
      sx={{ bgcolor: "background.paper", border: 0 }}
    />
  );
}
