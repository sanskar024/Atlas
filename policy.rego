package atlas.v1
import rego.v1
failed contains "encrypted" if {input.encrypted != true}
failed contains "owner" if {input.owner == null}
failed contains "retention" if {input.retention < 30}
failed contains "limits" if {input.limits != true}
