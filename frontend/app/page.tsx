"use client";
import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { Alert, AppBar, Box, Chip, Container, Paper, Stack, Toolbar, Typography } from "@mui/material";
import ReviewQueue from "@/components/ReviewQueue";
import { decide, get, type Listing, type PlanRow, type Summary } from "@/lib/api";

const PlanScorecard = dynamic(() => import("@/components/PlanScorecard"), { ssr: false });

function Kpi({ label, value, hint }: { label: string; value: number | string; hint?: string }) {
  return (
    <Paper elevation={0} sx={{ p: 2, flex: 1, border: "1px solid #e3e7ee" }}>
      <Typography fontSize={12} color="text.secondary" textTransform="uppercase" letterSpacing={0.5}>
        {label}
      </Typography>
      <Typography fontSize={28} fontWeight={700}>{value}</Typography>
      {hint && <Typography fontSize={11} color="text.secondary">{hint}</Typography>}
    </Paper>
  );
}

export default function Page() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [rows, setRows] = useState<Listing[]>([]);
  const [plans, setPlans] = useState<PlanRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [s, l, p] = await Promise.all([
        get<Summary>("/api/summary"),
        get<Listing[]>("/api/listings"),
        get<PlanRow[]>("/api/plans/scorecard"),
      ]);
      setSummary(s);
      setRows(l);
      setPlans(p);
      setError(null);
    } catch (e) {
      setError(`Cannot reach the API (${(e as Error).message}). Start it with: uvicorn api.main:app --port 8000`);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const onDecide = async (id: string, d: "accept" | "reject") => {
    await decide(id, d);
    load();
  };

  return (
    <Box sx={{ minHeight: "100vh" }}>
      <AppBar position="static" elevation={0}>
        <Toolbar>
          <Typography variant="h6" fontWeight={700} sx={{ flexGrow: 1 }}>
            DirectoryWatch <Typography component="span" fontWeight={400} sx={{ opacity: 0.8 }}>· Steward Console</Typography>
          </Typography>
          {summary && <Chip label={`scorer: ${summary.scorer}`} size="small" sx={{ color: "#fff", borderColor: "#ffffff80" }} variant="outlined" />}
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ py: 3 }}>
        <Alert severity="info" sx={{ mb: 2 }}>
          Demo mode: providers, NPIs and plans are <b>synthetic</b>. NPI check digits, NPPES matching and the review loop run for real.
          Live Plan-Net crawls and the trained XGBoost model plug in here next.
        </Alert>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

        {summary && (
          <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
            <Kpi label="Listings crawled" value={summary.listings} hint={`${summary.plans} plan directories`} />
            <Kpi label="Flagged for review" value={summary.flagged} hint="risk ≥ 0.50" />
            <Kpi label="NPI check-digit failures" value={summary.npi_check_digit_fail} hint="Luhn, 80840 prefix" />
            <Kpi label="Matched on name + address" value={summary.matched_by_name_address} hint="no usable NPI" />
            <Kpi label="Steward labels" value={summary.reviewed} hint={`${summary.confirmed_ghost} confirmed ghosts`} />
          </Stack>
        )}

        <Paper elevation={0} sx={{ p: 2, mb: 2, border: "1px solid #e3e7ee" }}>
          <Typography fontWeight={700} sx={{ mb: 1 }}>Review queue</Typography>
          <ReviewQueue rows={rows} onDecide={onDecide} />
        </Paper>

        <Paper elevation={0} sx={{ p: 2, border: "1px solid #e3e7ee" }}>
          <Typography fontWeight={700}>Plan scorecards</Typography>
          <Typography fontSize={12} color="text.secondary" sx={{ mb: 1 }}>Ghost-risk signals per directory</Typography>
          <Stack direction={{ xs: "column", md: "row" }} spacing={3} alignItems="center">
            <Box sx={{ flex: 2, minWidth: 0, width: "100%" }}>
              <PlanScorecard rows={plans} />
            </Box>
            <Stack spacing={1} sx={{ flex: 1, width: "100%" }}>
              {plans.map((p) => (
                <Stack key={p.plan} direction="row" justifyContent="space-between">
                  <Typography fontSize={13}>{p.plan}</Typography>
                  <Typography fontSize={13} fontWeight={600}>
                    {p.flagged}/{p.listings} flagged ({(p.flag_rate * 100).toFixed(0)}%)
                  </Typography>
                </Stack>
              ))}
            </Stack>
          </Stack>
        </Paper>
      </Container>
    </Box>
  );
}
