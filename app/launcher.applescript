property projectDir : "/Users/beyzagumus/ilan-takip"
property pageURL : "http://127.0.0.1:8765"
property serverPid : ""

on run
	set serverPid to do shell script "cd " & quoted form of projectDir & "; .venv/bin/python web.py > web.log 2>&1 < /dev/null & echo $!"
end run

on reopen
	open location pageURL
end reopen

on quit
	if serverPid is not "" then
		try
			do shell script "kill " & serverPid
		end try
	end if
	continue quit
end quit
