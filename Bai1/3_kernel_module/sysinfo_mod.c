/*
 * sysinfo_mod.c — Kernel module cung cap:
 *   /proc/sysmod/processes  — danh sach tien trinh (doc)
 *   /proc/sysmod/sysinfo    — thong tin he thong  (doc)
 *   /proc/sysmod/kill       — gui SIGTERM den PID  (ghi)
 */
#include <linux/init.h>
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sched.h>
#include <linux/sched/signal.h>
#include <linux/mm.h>
#include <linux/swap.h>
#include <linux/utsname.h>
#include <linux/uaccess.h>
#include <linux/signal.h>
#include <linux/pid.h>
#include <linux/fs.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Sinh vien");
MODULE_DESCRIPTION("System Info Module — process + sysinfo via /proc");
MODULE_VERSION("2.0");

#define PROC_DIR "sysmod"

static struct proc_dir_entry *proc_dir;

/* ── trang thai tien trinh thanh ky tu ── */
static char state_char(struct task_struct *t)
{
    unsigned int s = READ_ONCE(t->__state);
    if (READ_ONCE(t->exit_state) & EXIT_ZOMBIE) return 'Z';
    if (!s)                             return 'R';
    if (s & TASK_INTERRUPTIBLE)         return 'S';
    if (s & TASK_UNINTERRUPTIBLE)       return 'D';
    if (s & __TASK_STOPPED)             return 'T';
    if (s & __TASK_TRACED)              return 't';
    return '?';
}

/* ── /proc/sysmod/processes ── */
static int procs_show(struct seq_file *m, void *v)
{
    struct task_struct *task;
    seq_printf(m, "%-7s %-7s %-16s %-5s %-10s\n",
               "PID", "PPID", "NAME", "STATE", "VSIZE_KB");
    rcu_read_lock();
    for_each_process(task) {
        unsigned long vsize = 0;
        if (task->mm)
            vsize = task->mm->total_vm << (PAGE_SHIFT - 10);
        seq_printf(m, "%-7d %-7d %-16s %-5c %-10lu\n",
                   task->pid,
                   task->parent ? task->parent->pid : 0,
                   task->comm,
                   state_char(task),
                   vsize);
    }
    rcu_read_unlock();
    return 0;
}

static int procs_open(struct inode *i, struct file *f)
{
    return single_open(f, procs_show, NULL);
}

static const struct proc_ops procs_ops = {
    .proc_open    = procs_open,
    .proc_read    = seq_read,
    .proc_lseek   = seq_lseek,
    .proc_release = single_release,
};

/* ── /proc/sysmod/sysinfo ── */
static int sysinfo_show(struct seq_file *m, void *v)
{
    struct sysinfo si;
    int count = 0;
    struct task_struct *task;

    si_meminfo(&si);

    rcu_read_lock();
    for_each_process(task) count++;
    rcu_read_unlock();

    seq_printf(m, "Kernel:    %s\n", utsname()->release);
    seq_printf(m, "Hostname:  %s\n", utsname()->nodename);
    seq_printf(m, "CPUs:      %d\n", num_online_cpus());
    seq_printf(m, "MemTotal:  %lu KB\n", si.totalram  * si.mem_unit / 1024);
    seq_printf(m, "MemFree:   %lu KB\n", si.freeram   * si.mem_unit / 1024);
    seq_printf(m, "MemBuffer: %lu KB\n", si.bufferram * si.mem_unit / 1024);
    seq_printf(m, "Processes: %d\n", count);
    return 0;
}

static int sysinfo_open(struct inode *i, struct file *f)
{
    return single_open(f, sysinfo_show, NULL);
}

static const struct proc_ops sysinfo_ops = {
    .proc_open    = sysinfo_open,
    .proc_read    = seq_read,
    .proc_lseek   = seq_lseek,
    .proc_release = single_release,
};

/* ── /proc/sysmod/kill  (ghi PID → SIGTERM) ── */
static ssize_t kill_write(struct file *file, const char __user *ubuf,
                           size_t count, loff_t *pos)
{
    char kbuf[16] = {0};
    pid_t pid;
    struct pid *kpid;
    int ret;

    if (count > sizeof(kbuf) - 1) return -EINVAL;
    if (copy_from_user(kbuf, ubuf, count)) return -EFAULT;
    if (kstrtoint(kbuf, 10, &pid) || pid <= 1) return -EINVAL;

    rcu_read_lock();
    kpid = find_get_pid(pid);
    rcu_read_unlock();

    if (!kpid) return -ESRCH;

    ret = kill_pid(kpid, SIGTERM, 1);
    put_pid(kpid);

    if (!ret)
        printk(KERN_INFO "[sysmod] SIGTERM -> PID %d\n", pid);
    return ret ? ret : (ssize_t)count;
}

static const struct proc_ops kill_ops = {
    .proc_write  = kill_write,
    .proc_lseek  = noop_llseek,
};

/* ── init / exit ── */
static int __init sysmod_init(void)
{
    proc_dir = proc_mkdir(PROC_DIR, NULL);
    if (!proc_dir) return -ENOMEM;

    proc_create("processes", 0444, proc_dir, &procs_ops);
    proc_create("sysinfo",   0444, proc_dir, &sysinfo_ops);
    proc_create("kill",      0200, proc_dir, &kill_ops);

    printk(KERN_INFO "[sysmod] Loaded. /proc/%s/ ready.\n", PROC_DIR);
    return 0;
}

static void __exit sysmod_exit(void)
{
    remove_proc_entry("processes", proc_dir);
    remove_proc_entry("sysinfo",   proc_dir);
    remove_proc_entry("kill",      proc_dir);
    remove_proc_entry(PROC_DIR, NULL);
    printk(KERN_INFO "[sysmod] Unloaded.\n");
}

module_init(sysmod_init);
module_exit(sysmod_exit);
