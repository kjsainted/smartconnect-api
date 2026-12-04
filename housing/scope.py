from django.db.models import Q
from people.models import Person
from .models import Site, DwellingMembership


def person_for(user):
    return getattr(user, "person", None)


def managed_sites(user):
    return Site.objects.filter(administrator__user=user)


def visible_sites(user):
    return Site.objects.filter(
        Q(administrator__user=user) | Q(operators__person__user=user) |
        Q(dwellings__memberships__person__user=user) | Q(workers__person__user=user)
    ).distinct()


def visible_people(user, write=False):
    sites = managed_sites(user)
    if not write:
        sites = Site.objects.filter(Q(administrator__user=user) | Q(operators__person__user=user))
    registered = Q(registered_by__user=user) if managed_sites(user).exists() else Q(pk__in=[])
    return Person.objects.filter(
        Q(user=user) | registered |
        Q(dwelling_links__dwelling__site__in=sites) | Q(jobs__site__in=sites) |
        Q(managed_sites__in=sites)
    ).distinct()


def can_invite(user, access):
    person = person_for(user)
    if not person:
        return False
    if access.site.administrator_id == person.pk:
        return True
    homes = person.dwelling_links.filter(role=DwellingMembership.Role.ADMIN_OWNER,
                                         dwelling__site_id=access.site_id)
    if access.dwelling_id:
        homes = homes.filter(dwelling_id=access.dwelling_id)
    return homes.exists() and access.grants.filter(person=person, active=True).exists()
