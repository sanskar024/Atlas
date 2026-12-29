package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"strconv"
	"time"
)

type Record map[string]any
type Page struct {
	Resources []Record
	Items     []struct{ Spec Record }
	Planned   struct {
		Root struct{ Resources []struct{ Values Record } } `json:"root_module"`
	} `json:"planned_values"`
}

var invalid = errors.New("invalid page or receipt")

func collect(dir, url, key string, total int) error {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return err
	}
	defer root.Close()
	start := 0
	if b, e := root.ReadFile("cursor"); e == nil {
		start, err = strconv.Atoi(string(b))
		if err != nil || start < 0 || start > total {
			return invalid
		}
	} else if !os.IsNotExist(e) {
		return e
	}
	client := http.Client{Timeout: 5 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return invalid }}
	for i := start + 1; i <= total; i++ {
		f, e := root.Open(fmt.Sprintf("%d.json", i))
		if e != nil {
			return e
		}
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() || info.Size() > 262144 {
			f.Close()
			return invalid
		}
		b, e := io.ReadAll(io.LimitReader(f, 262145))
		f.Close()
		var p Page
		if e != nil || len(b) > 262144 || json.Unmarshal(b, &p) != nil {
			return invalid
		}
		rows := p.Resources
		for _, item := range p.Items {
			rows = append(rows, item.Spec)
		}
		for _, item := range p.Planned.Root.Resources {
			rows = append(rows, item.Values)
		}
		if len(rows) == 0 || len(rows) > 100 {
			return invalid
		}
		body, e := json.Marshal(rows)
		if e != nil {
			return e
		}
		req, e := http.NewRequest("POST", url+"/v1/batches", bytes.NewReader(body))
		if e != nil {
			return e
		}
		req.Header.Set("Authorization", "Bearer "+key)
		req.Header.Set("Content-Type", "application/json")
		res, e := client.Do(req)
		if e != nil {
			return e
		}
		var receipts []string
		e = json.NewDecoder(io.LimitReader(res.Body, 8192)).Decode(&receipts)
		res.Body.Close()
		if e != nil || res.StatusCode != 200 || len(receipts) != len(rows) {
			return invalid
		}
		for _, r := range receipts {
			if r != "accepted" && r != "duplicate" && r != "late" {
				return invalid
			}
		}
		if e = root.WriteFile("cursor.tmp", []byte(strconv.Itoa(i)), 0600); e != nil {
			return e
		}
		if e = root.Rename("cursor.tmp", "cursor"); e != nil {
			return e
		}
	}
	return nil
}
func main() {
	if len(os.Args) != 3 {
		panic("collector DIR PAGE_COUNT")
	}
	port := os.Getenv("ATLAS_PORT")
	if port == "" {
		port = "8000"
	}
	if v, err := strconv.Atoi(port); err != nil || v < 1 || v > 65535 {
		panic("invalid port")
	}
	n, e := strconv.Atoi(os.Args[2])
	if e != nil || n < 1 || n > 10000 || collect(os.Args[1], "http://127.0.0.1:"+port, os.Getenv("ATLAS_TOKEN"), n) != nil {
		fmt.Fprintln(os.Stderr, "collection interrupted, retry to resume")
		os.Exit(1)
	}
}
