import React, { useEffect, useState } from 'react';
import { apiFetch, updateUser, updateUserStatus } from '../../lib/api';
import { useFarmStore } from '../../store/useFarmStore';
import { Farm, User } from '../../types';
import { Users, UserPlus, MapPin, X, Pencil, Lock, Unlock } from 'lucide-react';
import { toast } from 'sonner';
import { Select } from '../ui/Select';
import { Tooltip } from '../ui/Tooltip';

type ManagedUser = User & { is_active?: number | boolean; created_at?: string };

export const UserManagementScreen: React.FC = () => {
  const currentUser = useFarmStore((s) => s.user);
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [userFarms, setUserFarms] = useState<Record<string, number[]>>({});
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'ADMIN' | 'OPERATOR'>('OPERATOR');
  const [assignedFarmIds, setAssignedFarmIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);

  const [editingUser, setEditingUser] = useState<ManagedUser | null>(null);
  const [editingFullName, setEditingFullName] = useState('');
  const [editingRole, setEditingRole] = useState<'ADMIN' | 'OPERATOR'>('OPERATOR');
  const [editingFarmIds, setEditingFarmIds] = useState<number[]>([]);
  const [savingUser, setSavingUser] = useState(false);

  const fetchData = async () => {
    try {
      const [usersRes, farmsRes, mappingRes] = await Promise.all([
        apiFetch<{ data: ManagedUser[] }>('/users'),
        apiFetch<{ data: Farm[] }>('/farms'),
        apiFetch<{ data: Record<string, number[]> }>('/users/farms'),
      ]);
      setUsers(usersRes.data);
      setFarms(farmsRes.data);
      setUserFarms(mappingRes.data || {});
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tải danh sách người dùng');
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (!editingUser) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setEditingUser(null);
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [editingUser]);

  const toggleFarmId = (list: number[], id: number) =>
    list.includes(id) ? list.filter((x) => x !== id) : [...list, id];

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await apiFetch('/users', {
        method: 'POST',
        body: JSON.stringify({
          email,
          full_name: fullName,
          password,
          role,
          assigned_farm_ids: role === 'OPERATOR' ? assignedFarmIds : [],
        }),
      });
      toast.success('Đã tạo người dùng mới thành công');
      setEmail('');
      setFullName('');
      setPassword('');
      setAssignedFarmIds([]);
      fetchData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tạo tài khoản');
    } finally {
      setLoading(false);
    }
  };

  const openUserEditor = (target: ManagedUser) => {
    setEditingUser(target);
    setEditingFullName(target.full_name);
    setEditingRole(target.role);
    setEditingFarmIds(userFarms[String(target.id)] || []);
  };

  const handleSaveUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingUser) return;
    setSavingUser(true);
    try {
      await updateUser(editingUser.id, {
        full_name: editingFullName.trim(),
        role: editingUser.id === currentUser?.id ? undefined : editingRole,
        assigned_farm_ids: editingRole === 'OPERATOR' ? editingFarmIds : [],
      });
      toast.success('Đã cập nhật thông tin người dùng');
      setEditingUser(null);
      fetchData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi cập nhật người dùng');
    } finally {
      setSavingUser(false);
    }
  };

  const handleToggleUserStatus = async (target: ManagedUser) => {
    const isActive = target.is_active === undefined ? true : Boolean(target.is_active);
    if (isActive && !window.confirm(`Khóa tài khoản "${target.full_name}" (${target.email})? Mọi phiên đăng nhập đang hoạt động sẽ bị thu hồi.`)) {
      return;
    }
    try {
      await updateUserStatus(target.id, !isActive);
      toast.success(isActive ? 'Đã khóa tài khoản và thu hồi phiên đăng nhập' : 'Đã mở khóa tài khoản');
      fetchData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi đổi trạng thái tài khoản');
    }
  };

  const farmNameById = new Map(farms.map((f) => [f.id, f.name]));

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
          <Users className="w-5 h-5 text-emerald-400" />
          <span>Quản lý Tài khoản & Phân quyền RBAC</span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Kiểm soát truy cập phân định 2 nhóm vai trò: Quản trị viên (Admin) và Người vận hành (Operator)
        </p>
      </div>

      {/* Form tạo mới */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2 mb-4">
          <UserPlus className="w-4 h-4 text-emerald-400" />
          <span>Thêm Người dùng / Cấp quyền Mới</span>
        </h3>

        <form onSubmit={handleCreateUser} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Họ và Tên</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="Nguyễn Văn A"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="ten@smartfarm.vn"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Mật khẩu</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="••••••••"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Vai trò (Role)</label>
              <Select<'OPERATOR' | 'ADMIN'>
                value={role}
                onChange={(val) => setRole(val)}
                ariaLabel="Chọn vai trò người dùng"
                buttonClassName="min-h-[38px] rounded-lg text-xs py-1.5"
                options={[
                  { value: 'OPERATOR', label: 'OPERATOR (Vận hành)' },
                  { value: 'ADMIN', label: 'ADMIN (Quản trị viên)' },
                ]}
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold py-2 rounded-lg transition"
              >
                {loading ? 'Đang tạo...' : 'Tạo Tài khoản'}
              </button>
            </div>
          </div>

          {role === 'OPERATOR' && farms.length > 0 && (
            <div className="pt-2 border-t border-slate-800/80">
              <div className="text-[11px] text-slate-400 mb-2 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-emerald-400" />
                <span>Nông trại được phân công (Operator chỉ xem/điều khiển các Farm được chọn)</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {farms.map((farm) => {
                  const selected = assignedFarmIds.includes(farm.id);
                  return (
                    <button
                      key={farm.id}
                      type="button"
                      onClick={() => setAssignedFarmIds((prev) => toggleFarmId(prev, farm.id))}
                      aria-pressed={selected}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                        selected
                          ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40'
                          : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700'
                      }`}
                    >
                      {farm.name}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </form>
      </div>

      {/* Danh sách người dùng */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-x-auto shadow-sm">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 font-semibold bg-slate-950/40">
              <th className="py-3 px-4">Họ và Tên</th>
              <th className="py-3 px-4">Email</th>
              <th className="py-3 px-4">Vai trò (Role)</th>
              <th className="py-3 px-4">Nông trại được phân công</th>
              <th className="py-3 px-4">Trạng thái</th>
              <th className="py-3 px-4 text-right">Thao tác</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {users.map((u) => {
              const ids = userFarms[String(u.id)] || [];
              const isActive = u.is_active === undefined ? true : Boolean(u.is_active);
              const isSelf = u.id === currentUser?.id;
              return (
                <tr key={u.id} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-semibold text-slate-200">{u.full_name}</td>
                  <td className="py-3 px-4 text-slate-400 font-mono text-[11px]">{u.email}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        u.role === 'ADMIN'
                          ? 'bg-purple-500/10 text-purple-400 border border-purple-500/20'
                          : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    {u.role === 'ADMIN' ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/20">
                        Toàn bộ nông trại
                      </span>
                    ) : (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {ids.length === 0 ? (
                          <span className="text-slate-500 text-[11px]">Chưa gán</span>
                        ) : (
                          ids.map((fid) => (
                            <span
                              key={fid}
                              className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-200 border border-slate-700"
                            >
                              {farmNameById.get(fid) || `Farm #${fid}`}
                            </span>
                          ))
                        )}
                        <Tooltip
                          title="Gán nông trại"
                          description="Mở hộp thoại chỉnh sửa các nông trại Operator này được phép quản lý."
                        >
                          <button
                            type="button"
                            onClick={() => openUserEditor(u)}
                            className="px-2 py-0.5 rounded text-[10px] font-semibold text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/10 transition"
                          >
                            Gán Farm
                          </button>
                        </Tooltip>
                      </div>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span
                      className={`font-medium text-[11px] flex items-center gap-1.5 ${
                        isActive ? 'text-emerald-400' : 'text-rose-400'
                      }`}
                    >
                      <span
                        className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-emerald-400' : 'bg-rose-400'}`}
                      />
                      {isActive ? 'Đang hoạt động' : 'Đã khóa'}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex items-center justify-end gap-1">
                      <Tooltip
                        title="Sửa tài khoản"
                        description="Chỉnh sửa họ tên, vai trò và nông trại phân công của tài khoản này."
                        placement="left"
                      >
                        <button
                          type="button"
                          onClick={() => openUserEditor(u)}
                          aria-label={`Sửa tài khoản ${u.email}`}
                          className="min-h-[36px] min-w-[36px] inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-emerald-400 hover:bg-slate-800 transition"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                      </Tooltip>
                      <Tooltip
                        title={isSelf ? 'Không thể tự khóa' : isActive ? 'Khóa tài khoản' : 'Mở khóa tài khoản'}
                        description={
                          isSelf
                            ? 'Hệ thống chặn tự khóa tài khoản đang đăng nhập để tránh mất quyền quản trị.'
                            : isActive
                            ? 'Vô hiệu hóa tài khoản và thu hồi ngay toàn bộ phiên đăng nhập đang mở.'
                            : 'Kích hoạt lại tài khoản để người dùng có thể đăng nhập trở lại.'
                        }
                        placement="left"
                      >
                        <button
                          type="button"
                          disabled={isSelf}
                          onClick={() => handleToggleUserStatus(u)}
                          aria-label={isActive ? `Khóa tài khoản ${u.email}` : `Mở khóa tài khoản ${u.email}`}
                          className={`min-h-[36px] min-w-[36px] inline-flex items-center justify-center rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed ${
                            isActive
                              ? 'text-slate-400 hover:text-rose-400 hover:bg-rose-500/10'
                              : 'text-emerald-400 hover:bg-emerald-500/10'
                          }`}
                        >
                          {isActive ? <Lock className="w-4 h-4" /> : <Unlock className="w-4 h-4" />}
                        </button>
                      </Tooltip>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Modal sửa thông tin & gán Farm */}
      {editingUser && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="edit-user-modal-title"
          onClick={() => setEditingUser(null)}
        >
          <form
            onSubmit={handleSaveUser}
            className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div>
                <h3 id="edit-user-modal-title" className="text-sm font-bold text-slate-100">
                  Cập nhật tài khoản
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">{editingUser.email}</p>
              </div>
              <Tooltip title="Đóng hộp thoại" description="Hủy thay đổi và đóng cửa sổ." placement="left">
                <button
                  type="button"
                  onClick={() => setEditingUser(null)}
                  aria-label="Đóng hộp thoại sửa tài khoản"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
                >
                  <X className="w-4 h-4" />
                </button>
              </Tooltip>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Họ và Tên</label>
                <input
                  type="text"
                  required
                  value={editingFullName}
                  onChange={(e) => setEditingFullName(e.target.value)}
                  className="w-full min-h-[38px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Vai trò (Role)</label>
                {editingUser.id === currentUser?.id ? (
                  <div className="px-3 py-2 rounded-lg bg-slate-800/60 border border-slate-700 text-xs text-slate-300">
                    {editingRole} (Không thể tự hạ quyền tài khoản đang đăng nhập)
                  </div>
                ) : (
                  <Select<'OPERATOR' | 'ADMIN'>
                    value={editingRole}
                    onChange={(val) => setEditingRole(val)}
                    ariaLabel="Chọn vai trò khi sửa người dùng"
                    buttonClassName="min-h-[38px] rounded-lg text-xs py-1.5"
                    options={[
                      { value: 'OPERATOR', label: 'OPERATOR (Vận hành)' },
                      { value: 'ADMIN', label: 'ADMIN (Quản trị viên)' },
                    ]}
                  />
                )}
              </div>

              {editingRole === 'OPERATOR' && (
                <div>
                  <span className="block text-[11px] text-slate-400 mb-1.5">Nông trại phân công</span>
                  <div className="space-y-2 max-h-52 overflow-y-auto">
                    {farms.map((farm) => {
                      const selected = editingFarmIds.includes(farm.id);
                      return (
                        <button
                          key={farm.id}
                          type="button"
                          onClick={() => setEditingFarmIds((prev) => toggleFarmId(prev, farm.id))}
                          aria-pressed={selected}
                          className={`w-full text-left px-3 py-2.5 rounded-xl border text-xs flex items-center justify-between transition ${
                            selected
                              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                              : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700'
                          }`}
                        >
                          <span className="font-medium truncate">{farm.name}</span>
                          <span className="text-[10px] font-mono ml-2">
                            {selected ? 'Đã gán' : 'Chưa gán'}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingUser(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 transition"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={savingUser}
                className="px-4 py-2 rounded-lg text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 transition"
              >
                {savingUser ? 'Đang lưu...' : 'Lưu thay đổi'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
