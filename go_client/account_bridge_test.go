package main

import (
	"bufio"
	"context"
	"encoding/base64"
	"encoding/json"
	"os"
	"strings"
	"testing"
	"time"
)

// A failed optional channel must never cancel another channel's credential wait.
func TestAccountCredentialFailureIsScopedToItsLink(t *testing.T) {
	const waiting = "graphite_teams_guest_2_v1"
	const failed = "graphite_teams_guest_3_v1"
	invalidateInjectedTurnCreds(waiting)
	drainTurnCredsResult()
	old := os.Stdout
	reader, writer, err := os.Pipe()
	if err != nil {
		t.Fatal(err)
	}
	os.Stdout = writer
	defer func() { os.Stdout = old; reader.Close(); writer.Close() }()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	done := make(chan error, 1)
	go func() {
		u, _, _, e := requestAccountTurnCreds(ctx, waiting, 100)
		if e == nil && u != "synthetic-user" {
			e = context.Canceled
		}
		done <- e
	}()
	line, err := bufio.NewReader(reader).ReadString('\n')
	if err != nil || !strings.Contains(line, "VK_AUTH_REQUIRED|"+waiting) {
		t.Fatalf("missing request notification: %v", err)
	}
	handleTurnCredsStdinLine("TURN_CREDS|error:" + failed + "|UNAVAILABLE")
	select {
	case err := <-done:
		t.Fatalf("unrelated channel failure terminated waiter: %v", err)
	case <-time.After(75 * time.Millisecond):
	}
	raw, _ := json.Marshal(turnCredsPayload{User: "synthetic-user", Pass: "synthetic-password", URLs: []string{"turn:example.invalid:3478"}})
	handleTurnCredsStdinLine("TURN_CREDS|" + waiting + "|" + base64.StdEncoding.EncodeToString(raw))
	select {
	case err := <-done:
		if err != nil {
			t.Fatalf("healthy channel did not receive its credentials: %v", err)
		}
	case <-time.After(time.Second):
		t.Fatal("healthy waiter stalled")
	}
}
