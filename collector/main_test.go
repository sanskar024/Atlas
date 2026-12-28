package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
)

func TestResume(t *testing.T) {
	d := t.TempDir()
	for _, p := range []string{"1", "2"} {
		os.WriteFile(filepath.Join(d, p+".json"), []byte(`{"Resources":[{"id":"`+p+`"}]}`), 0600)
	}
	count := 0
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		count++
		if count == 2 {
			w.WriteHeader(429)
			return
		}
		w.Write([]byte(`["accepted"]`))
	}))
	defer s.Close()
	if collect(d, s.URL, "", 2) == nil || collect(d, s.URL, "", 2) != nil || count != 3 {
		t.Fatal(count)
	}
}
