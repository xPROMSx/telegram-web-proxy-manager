"""Effective leaf-cgroup limits and isolated candidate readiness."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('isolation_safety',ROOT/'lib/safety.py')
s=importlib.util.module_from_spec(spec); sys.modules[spec.name]=s; spec.loader.exec_module(s)

GOOD='253:0 rbps=max wbps=4194304 riops=max wiops=max\n'


class IsolationIOTests(unittest.TestCase):
    def test_effective_write_limit_accepts_systemd_backing_device(self):
        for device in ('253:0','8:0','259:17'):
            s.update_isolated_io_contract(GOOD.replace('253:0',device))

    def test_missing_or_wrong_write_limit_refused(self):
        for raw in ('',GOOD.replace('wbps=4194304','wbps=max'),
                    GOOD.replace('wbps=4194304','wbps=4194305'),
                    GOOD.replace(' wbps=4194304','')):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                s.update_isolated_io_contract(raw)

    def test_malformed_ambiguous_or_extra_effective_limits_refused(self):
        for raw in ('malformed\n',GOOD.replace('253:0','invalid'),
                    GOOD.replace('riops=max','wbps=4194304'),
                    GOOD.replace('riops=max','riops=1'),
                    GOOD+'8:0 rbps=max wbps=4194304 riops=max wiops=max\n',
                    GOOD+'\n',GOOD.replace('wiops=max','wiops=max unknown=max')):
            with self.subTest(raw=raw),self.assertRaises(ValueError):
                s.update_isolated_io_contract(raw)

    def run_to_io_boundary(self, values):
        class AcceptedIO(Exception): pass
        identity=json.dumps(dict(schema=1,uid=999,gid=999)).encode()
        # Conditional filesystem device is 253:1; consulting st_dev to select
        # an io.max row is forbidden. The effective backing device is 253:0.
        filesystem_device=s.os.makedev(253,1)
        self.assertNotEqual(f'{s.os.major(filesystem_device)}:{s.os.minor(filesystem_device)}',GOOD.split()[0])
        with patch.object(s,'update_private_directory'), patch.object(s,'update_read',return_value=identity), \
             patch.object(s.os,'geteuid',return_value=0), patch.object(s.os,'getpid',return_value=1), \
             patch.object(Path,'read_text',autospec=True,side_effect=lambda path: values[str(path)]), \
             patch.object(Path,'stat',side_effect=AssertionError('must not guess backing device from st_dev')), \
             patch.object(s.os.environ,'clear',side_effect=AcceptedIO):
            with self.assertRaises(AcceptedIO): s.update_isolated_run('/trusted/private/root','3.5.12','parseonly')

    def values(self):
        leaf='/sys/fs/cgroup/system.slice/test.service/'
        return {'/proc/self/cgroup':'0::/system.slice/test.service\n',
                leaf+'memory.max':str(1024**3)+'\n',leaf+'pids.max':'4096\n',
                leaf+'cpu.max':'200000 100000\n',leaf+'io.max':GOOD}

    def test_partition_device_mismatch_passes_actual_isolated_entry(self):
        self.run_to_io_boundary(self.values())

    def test_other_resource_limits_remain_strict(self):
        for resource,bad in (('memory.max','max'),('pids.max','4097'),('cpu.max','100000 100000')):
            values=self.values(); values['/sys/fs/cgroup/system.slice/test.service/'+resource]=bad
            with self.subTest(resource=resource),self.assertRaises(ValueError): self.run_to_io_boundary(values)

    def simulate(self, mode, replies):
        # Real supervisor flow with synthetic namespaces, process and transport.
        values=self.values(); values['/proc/2/status']='CapEff: 0000000000001000\n'
        settings={'web':{'vhosts':[{'decoy':{'mode':'static_directory'}}]}}
        identity=json.dumps(dict(schema=1,uid=999,gid=999)).encode()
        digest=dict(size=0,sha256=s.hashlib.sha256(b'').hexdigest())
        def command(argv, **kwargs):
            if argv[-1]=='--version': return b'Telemt 3.5.12'
            if argv[-1].endswith('/unknown.toml'): raise s.UpdateCommandFailed(1)
            if argv[0]=='ss': return b'127.0.0.1:18080 pid=2,'
            return b''
        def spawn(*args, **kwargs):
            child=Mock(pid=2,returncode=0)
            child.poll.return_value=None
            child.send_signal.side_effect=lambda _sig:setattr(child.poll,'return_value',0)
            return child
        with patch.multiple(s,update_private_directory=Mock(),update_read=Mock(return_value=identity),
                update_run=command,update_write=Mock(),update_write_json=Mock(),runtime_contract=Mock(),
                read_config=Mock(return_value=settings),update_hash=Mock(return_value=digest),
                update_quota_preserve=Mock(),UpdateWEBProbe=Mock()), \
             patch.multiple(s.os,geteuid=lambda:0,getpid=lambda:1,read=lambda *_:b'',chown=Mock(),set_blocking=Mock()), \
             patch.dict(s.os.environ),patch.object(Path,'chmod'),patch.object(Path,'read_text',lambda path:values[str(path)]), \
             patch.object(s.subprocess,'Popen',side_effect=spawn),patch.object(s.time,'sleep') as wait:
            probe=s.UpdateWEBProbe.return_value
            probe.request.side_effect=replies
            def waiting(_delay):
                self.assertIs(replies[probe.request.call_count-1],ConnectionRefusedError,'wait after HTTP response')
            wait.side_effect=waiting
            s.update_isolated_run('/trusted/private/root','3.5.12',mode)
            self.assertEqual(wait.call_count,1)
            self.assertEqual(s.update_quota_preserve.call_count,probe.run.call_count)
            return probe.run.call_args_list

    def test_wait_only_for_listener_then_full_precheck_and_two_short_rehearsals(self):
        ready=(200,{},b'')
        self.assertEqual(self.simulate('precheck',[ConnectionRefusedError,ready]),[call(full=True)])
        self.assertEqual(self.simulate('rehearsal',[ConnectionRefusedError,ready,ready]),[call(full=False)]*2)

    def test_failed_index_response_is_not_a_warmup_retry(self):
        with self.assertRaisesRegex(ValueError,'private index response'):
            self.simulate('precheck',[(503,{},b''),(200,{},b'')])


if __name__=='__main__': unittest.main()
