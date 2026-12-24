package main

import (
 "encoding/json"
 "fmt"
 "net/http/httptest"
 "net/http"
 "net/url"
 "strings"
 "testing"
)
func quotaTestSetup(t *testing.T,n int) {
 graphiteTestDB(t)
 old:=serverWrapKeys
 serverWrapKeys=newWrapKeyStore()
 t.Cleanup(func(){serverWrapKeys=old;setAdminAPIToken("")})
 setAdminAPIToken("quota-test-admin")
 db.Passwords=map[string]*PasswordEntry{}
 for i:=0;i<n;i++ {db.Passwords[fmt.Sprintf("existing-%d",i)]=&PasswordEntry{Label:fmt.Sprint(i),VkHash:"test-call",MaxDevices:1}}
}
func quotaCreate(t *testing.T)*httptest.ResponseRecorder {
 t.Helper()
 form:=url.Values{"vk_hash":{"test-call"},"label":{"quota regression"},"days":{"1"},"max_devices":{"1"}}
 r:=httptest.NewRequest("POST","/admin/passwords",strings.NewReader(form.Encode()))
 r.Header.Set("Authorization","Bearer quota-test-admin")
 r.Header.Set("Content-Type","application/x-www-form-urlencoded")
 w:=httptest.NewRecorder();handleAdminCreatePassword(w,r);return w
}
func TestAdminCanCreateEleventhUser(t *testing.T){
 quotaTestSetup(t,10)
 w:=quotaCreate(t)
 if w.Code!=200||len(db.Passwords)!=11 {t.Fatalf("eleventh user refused: status %d",w.Code)}
}
func TestAdminQuotaConflictDoesNotMutateUsers(t *testing.T){
 quotaTestSetup(t,maxGeneratedPasswords)
 w:=quotaCreate(t)
 if w.Code!=409||len(db.Passwords)!=maxGeneratedPasswords||len(serverWrapKeys.entries)!=0 {t.Fatal("quota conflict mutated state or returned wrong status")}
 if !strings.Contains(w.Body.String(),"password limit reached (max 100)"){t.Fatal("missing actionable quota error")}
}
func TestAdminInfoReportsQuotaOnlyAfterAuthorization(t *testing.T){
 quotaTestSetup(t,10)
 mux:=http.NewServeMux();registerGraphiteRoutes(mux)
 for _,authorized:=range []bool{false,true}{
  r:=httptest.NewRequest("GET","/admin/info",nil)
  if authorized {r.Header.Set("Authorization","Bearer quota-test-admin")}
  w:=httptest.NewRecorder();mux.ServeHTTP(w,r)
  if !authorized {if w.Code!=401 {t.Fatal("quota metadata leaked without auth")};continue}
  var v struct{Max int `json:"maxUsers"`;Count int `json:"userCount"`}
  if json.Unmarshal(w.Body.Bytes(),&v)!=nil||v.Max!=100||v.Count!=10 {t.Fatal("incorrect quota metadata")}
 }
}
